import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';
import 'package:portana_mobile/access_history.dart';
import 'package:portana_mobile/demo_access_history.dart';
import 'package:portana_mobile/auth_service.dart';
import 'package:portana_mobile/demo_auth.dart';
import 'package:portana_mobile/main.dart';
import 'package:portana_mobile/porter_panel.dart';
import 'package:portana_mobile/session_page.dart';
import 'package:portana_mobile/team_page.dart';

const apiUrl = 'http://localhost:8000/api/v1';

Future<void> fillInLogin(WidgetTester tester) async {
  await tester.enterText(
    find.byType(TextFormField).first,
    'conta@portana.example',
  );
  await tester.enterText(find.byType(TextFormField).last, 'senha-teste');
  await tester.pumpAndSettle();
  await tester.ensureVisible(find.text('Entrar'));
  await tester.pumpAndSettle();
  await tester.tap(find.text('Entrar'));
}

void main() {
  testWidgets('Painel do porteiro mostra vazio e permite recuperar de erro', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(320, 568));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    const history = DemoAccessHistory();
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: PorterPanel(loadHistory: history.fetch, demo: history),
        ),
      ),
    );
    await tester.pumpAndSettle();
    Future<void> tapVisible(String label) async {
      final item = find.text(label);
      await tester.scrollUntilVisible(
        item,
        100,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.pumpAndSettle();
      await tester.tap(item);
      await tester.pumpAndSettle();
    }

    await tapVisible('Estados de demonstração');
    await tapVisible('Lista vazia');
    expect(find.text('Nenhuma tentativa registrada'), findsOneWidget);
    await tapVisible('Erro de atualização');
    expect(find.text('Não foi possível carregar o histórico.'), findsOneWidget);
    await tapVisible('Tentar novamente');
    expect(find.text('Permitido'), findsWidgets);
    expect(tester.takeException(), isNull);
  });

  const roles = {
    'admin': UserRole.admin,
    'porteiro': UserRole.porter,
    'morador': UserRole.resident,
  };

  for (final MapEntry(key: apiRole, value: role) in roles.entries) {
    testWidgets('Login usa o perfil $apiRole retornado pela API', (
      tester,
    ) async {
      if (role == UserRole.admin) {
        await tester.binding.setSurfaceSize(const Size(1280, 800));
        addTearDown(() => tester.binding.setSurfaceSize(null));
      }
      final calls = <String>[];
      final historyResponse = Completer<http.Response>();
      final client = MockClient((request) async {
        calls.add('${request.method} ${request.url}');
        if (request.method == 'POST') {
          expect(jsonDecode(request.body), {
            'email': 'conta@portana.example',
            'password': 'senha-teste',
          });
          return http.Response('{"access_token":"token-teste"}', 200);
        }
        expect(request.headers['Authorization'], 'Bearer token-teste');
        if (request.url.path.endsWith('/access-attempts')) {
          return historyResponse.future;
        }
        return http.Response(
          '{"name":"Conta de teste","email":"conta@portana.example","role":"$apiRole"}',
          200,
        );
      });
      addTearDown(client.close);
      await tester.pumpWidget(
        PortanaApp(
          auth: AuthService(apiUrl: apiUrl, client: client),
          history: AccessHistoryApi(apiUrl: apiUrl, client: client),
        ),
      );
      expect(find.byType(NavigationBar), findsNothing);
      await fillInLogin(tester);
      if (role == UserRole.porter) {
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 450));
        expect(find.text('Carregando tentativas…'), findsOneWidget);
        historyResponse.complete(
          http.Response(
            '''
          [
            {"user_id":"USR-1","access_point":"Garagem","occurred_at":"2026-12-22T12:00:00","authorized_access":true,"denial_reason":"none","decision":"allowed"},
            {"user_id":"USR-2","access_point":"Portão principal","occurred_at":"2026-12-22T11:00:00","authorized_access":false,"denial_reason":"credential_expired","decision":"credential_expired"}
          ]
          ''',
            200,
            headers: {'content-type': 'application/json; charset=utf-8'},
          ),
        );
      }
      await tester.pumpAndSettle();

      expect(calls, [
        'POST $apiUrl/auth/login',
        'GET $apiUrl/users/me',
        if (role == UserRole.porter) 'GET $apiUrl/access-attempts?limit=50',
      ]);
      final page = role == UserRole.porter
          ? find.byType(PorterPanel)
          : find.text(role.startTitle);
      final sessionContext = tester.element(page);
      expect(ModalRoute.of(sessionContext)?.settings.name, role.route);
      expect(find.text(role.startTitle), findsOneWidget);
      expect(find.text(role.label), findsOneWidget);
      if (role == UserRole.porter) {
        expect(find.text('Permitido'), findsOneWidget);
        expect(find.text('Recusado'), findsOneWidget);
        await tester.tap(find.text('USR-2'));
        await tester.pumpAndSettle();
        expect(
          find.text('Acesso recusado. Credencial expirada.'),
          findsOneWidget,
        );
        await tester.tap(find.text('Fechar'));
        await tester.pumpAndSettle();
      } else if (role == UserRole.resident) {
        expect(find.text('Acesso permitido.'), findsOneWidget);
      }

      if (role == UserRole.resident) {
        expect(find.byType(NavigationBar), findsNothing);
      } else {
        await tester.binding.setSurfaceSize(const Size(320, 680));
        addTearDown(() => tester.binding.setSurfaceSize(null));
        await tester.pumpAndSettle();
        final bar = find.byType(NavigationBar);
        final teamNavigator = find.descendant(
          of: find.byType(TeamPage),
          matching: find.byType(Navigator),
        );
        Finder tab(String label) =>
            find.descendant(of: bar, matching: find.text(label));

        expect(tester.widget<NavigationBar>(bar).selectedIndex, 0);
        await tester.tap(tab('Acessos'));
        await tester.pumpAndSettle();
        final access = find.descendant(
          of: teamNavigator,
          matching: find.text('Acessos'),
        );
        expect(
          ModalRoute.of(tester.element(access))?.settings.name,
          '${role.route}/acessos',
        );
        expect(tester.widget<NavigationBar>(bar).selectedIndex, 1);

        await tester.tap(tab('Conta'));
        await tester.pumpAndSettle();
        final account = find.byType(SessionPage);
        expect(
          ModalRoute.of(tester.element(account))?.settings.name,
          '${role.route}/conta',
        );
        expect(tester.widget<NavigationBar>(bar).selectedIndex, 2);
        expect(find.text('Minha conta'), findsOneWidget);
        expect(find.text('Conta de teste'), findsOneWidget);

        await tester.binding.handlePopRoute();
        await tester.pumpAndSettle();
        expect(tester.widget<NavigationBar>(bar).selectedIndex, 0);
        expect(page, findsOneWidget);
        if (role == UserRole.porter) {
          expect(find.text('Permitido'), findsOneWidget);
          expect(
            calls.where((call) => call.contains('/access-attempts')),
            hasLength(1),
          );
        }

        await tester.tap(tab('Conta'));
        await tester.pumpAndSettle();
      }

      await tester.ensureVisible(find.text('Sair'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Sair'));
      await tester.pumpAndSettle();
      expect(find.text('Bem-vindo ao Portana'), findsOneWidget);
      expect(page, findsNothing);
      expect(find.byType(NavigationBar), findsNothing);
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets('Carrega e exibe recusa em tela estreita', (tester) async {
    await tester.binding.setSurfaceSize(const Size(320, 568));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    final response = Completer<http.Response>();
    final client = MockClient((_) => response.future);
    addTearDown(client.close);
    await tester.pumpWidget(
      PortanaApp(
        auth: AuthService(apiUrl: apiUrl, client: client),
        history: AccessHistoryApi(apiUrl: apiUrl, client: client),
        demo: const DemoAuth(),
      ),
    );
    final toggle = find.byTooltip('Mostrar senha');
    await tester.ensureVisible(toggle);
    await tester.pumpAndSettle();
    await tester.tap(toggle);
    await tester.pump();
    expect(find.byTooltip('Ocultar senha'), findsOneWidget);
    await fillInLogin(tester);
    await tester.pump();
    expect(find.text('Entrando…'), findsOneWidget);

    response.complete(http.Response('', 401));
    await tester.pumpAndSettle();
    expect(find.textContaining('E-mail ou senha inválidos.'), findsOneWidget);
    expect(find.text('Entrar'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Demonstração abre um perfil sem usar a API', (tester) async {
    await tester.binding.setSurfaceSize(const Size(320, 568));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    final client = MockClient(
      (_) async => throw StateError('Solicitação inesperada'),
    );
    addTearDown(client.close);
    await tester.pumpWidget(
      PortanaApp(
        auth: AuthService(apiUrl: apiUrl, client: client),
        history: AccessHistoryApi(apiUrl: apiUrl, client: client),
        demo: const DemoAuth(),
      ),
    );

    final button = find.text('Morador');
    await tester.ensureVisible(button);
    await tester.pumpAndSettle();
    await tester.tap(button);
    await tester.pumpAndSettle();
    expect(find.text('Minha conta'), findsOneWidget);
    expect(find.text('Sessão de demonstração iniciada.'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}

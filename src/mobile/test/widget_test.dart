import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';
import 'package:portana_mobile/auth_service.dart';
import 'package:portana_mobile/demo_auth.dart';
import 'package:portana_mobile/main.dart';
import 'package:portana_mobile/session_page.dart';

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
        return http.Response(
          '{"name":"Conta de teste","email":"conta@portana.example","role":"$apiRole"}',
          200,
        );
      });
      addTearDown(client.close);
      await tester.pumpWidget(
        PortanaApp(
          auth: AuthService(apiUrl: apiUrl, client: client),
        ),
      );
      await fillInLogin(tester);
      await tester.pumpAndSettle();

      expect(calls, ['POST $apiUrl/auth/login', 'GET $apiUrl/users/me']);
      final sessionContext = tester.element(find.byType(SessionPage));
      expect(ModalRoute.of(sessionContext)?.settings.name, role.route);
      expect(find.text(role.startTitle), findsOneWidget);
      expect(find.text(role.label), findsOneWidget);
      expect(find.text('Acesso permitido.'), findsOneWidget);

      await tester.tap(find.text('Sair'));
      await tester.pumpAndSettle();
      expect(find.text('Bem-vindo ao Portana'), findsOneWidget);
      expect(find.byType(SessionPage), findsNothing);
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

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'access_history.dart';
import 'auth_service.dart';
import 'demo_access_history.dart';
import 'demo_auth.dart';
import 'login_art.dart';
import 'login_page.dart';
import 'porter_panel.dart';
import 'session_page.dart';
import 'team_page.dart';

void main() {
  const configuredUrl = String.fromEnvironment('PORTANA_API_URL');
  final localHost = !kIsWeb && defaultTargetPlatform == TargetPlatform.android
      ? '10.0.2.2'
      : 'localhost';
  final apiUrl = configuredUrl.isEmpty
      ? 'http://$localHost:8000/api/v1'
      : configuredUrl;
  final client = http.Client();
  const demoEnabled = bool.fromEnvironment(
    'PORTANA_DEMO',
    defaultValue: kDebugMode,
  );
  runApp(
    PortanaApp(
      auth: AuthService(apiUrl: apiUrl, client: client),
      history: AccessHistoryApi(apiUrl: apiUrl, client: client),
      demo: demoEnabled ? const DemoAuth() : null,
    ),
  );
}

class PortanaApp extends StatelessWidget {
  const PortanaApp({
    super.key,
    required this.auth,
    required this.history,
    this.demo,
  });

  final AuthService auth;
  final AccessHistoryApi history;
  final DemoAuth? demo;

  Widget _login() =>
      LoginPage(auth: auth, demo: demo, onSignedIn: _openSession);

  void _openSession(BuildContext context, AuthSession session) {
    final token = session.accessToken;
    final demoHistory = token == null ? DemoAccessHistory() : null;
    Navigator.of(context).pushReplacement<void, void>(
      MaterialPageRoute<void>(
        settings: RouteSettings(name: session.role.route),
        builder: (context) {
          void signOut() {
            Navigator.of(context).pushReplacement<void, void>(
              MaterialPageRoute<void>(
                settings: const RouteSettings(name: '/'),
                builder: (_) => _login(),
              ),
            );
          }

          if (session.role == UserRole.resident) {
            return SessionPage(session: session, onSignOut: signOut);
          }

          return TeamPage(
            session: session,
            onSignOut: signOut,
            simulate: token == null
                ? demoHistory!.simulate
                : (request) => history.simulate(token, request),
            simulationExamples: session.isDemo
                ? DemoAccessHistory.simulationExamples
                : const [],
            panelBuilder: session.role == UserRole.porter
                ? (version) => PorterPanel(
                    historyVersion: version,
                    demo: demoHistory,
                    loadHistory: token == null
                        ? demoHistory!.fetch
                        : () => history.fetch(token),
                  )
                : null,
          );
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = ColorScheme.fromSeed(seedColor: PortanaColors.petrol)
        .copyWith(
          primary: PortanaColors.petrol,
          surface: Colors.white,
          onSurface: PortanaColors.ink,
          onSurfaceVariant: PortanaColors.muted,
          outline: PortanaColors.line,
          error: PortanaColors.error,
        );
    final border = OutlineInputBorder(
      borderRadius: BorderRadius.circular(12),
      borderSide: const BorderSide(color: PortanaColors.line),
    );
    final buttonShape = RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(12),
    );

    return MaterialApp(
      title: 'Portana',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: colors,
        scaffoldBackgroundColor: PortanaColors.paper,
        inputDecorationTheme: InputDecorationThemeData(
          filled: true,
          fillColor: Colors.white,
          contentPadding: const EdgeInsets.symmetric(
            horizontal: 14,
            vertical: 14,
          ),
          hintStyle: const TextStyle(color: PortanaColors.muted, fontSize: 14),
          prefixIconColor: PortanaColors.muted,
          suffixIconColor: PortanaColors.muted,
          border: border,
          enabledBorder: border,
          focusedBorder: border.copyWith(
            borderSide: const BorderSide(color: PortanaColors.petrol, width: 2),
          ),
          errorMaxLines: 3,
        ),
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
            minimumSize: const Size(0, 48),
            shape: buttonShape,
            textStyle: const TextStyle(
              fontWeight: FontWeight.w700,
              fontSize: 14,
            ),
          ),
        ),
        outlinedButtonTheme: OutlinedButtonThemeData(
          style: OutlinedButton.styleFrom(
            minimumSize: const Size(0, 48),
            backgroundColor: Colors.white,
            side: const BorderSide(color: PortanaColors.line),
            shape: buttonShape,
            textStyle: const TextStyle(
              fontWeight: FontWeight.w700,
              fontSize: 14,
            ),
          ),
        ),
      ),
      home: _login(),
    );
  }
}

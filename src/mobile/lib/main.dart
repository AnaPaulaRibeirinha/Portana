import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'auth_service.dart';
import 'demo_auth.dart';
import 'login_art.dart';
import 'login_page.dart';
import 'session_page.dart';

void main() {
  const configuredUrl = String.fromEnvironment('PORTANA_API_URL');
  final localHost = !kIsWeb && defaultTargetPlatform == TargetPlatform.android
      ? '10.0.2.2'
      : 'localhost';
  final auth = AuthService(
    apiUrl: configuredUrl.isEmpty
        ? 'http://$localHost:8000/api/v1'
        : configuredUrl,
    client: http.Client(),
  );
  const demoEnabled = bool.fromEnvironment(
    'PORTANA_DEMO',
    defaultValue: kDebugMode,
  );
  runApp(PortanaApp(auth: auth, demo: demoEnabled ? const DemoAuth() : null));
}

class PortanaApp extends StatelessWidget {
  const PortanaApp({super.key, required this.auth, this.demo});

  final AuthService auth;
  final DemoAuth? demo;

  Widget _login() =>
      LoginPage(auth: auth, demo: demo, onSignedIn: _openSession);

  void _openSession(BuildContext context, AuthSession session) {
    Navigator.of(context).pushReplacement<void, void>(
      MaterialPageRoute<void>(
        settings: RouteSettings(name: session.role.route),
        builder: (context) => SessionPage(
          session: session,
          onSignOut: () => Navigator.of(context).pushReplacement<void, void>(
            MaterialPageRoute<void>(
              settings: const RouteSettings(name: '/'),
              builder: (_) => _login(),
            ),
          ),
        ),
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

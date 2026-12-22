import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

enum UserRole {
  admin('Administrador', '/administrador', 'Painel da portaria'),
  porter('Porteiro', '/porteiro', 'Painel da portaria'),
  resident('Morador', '/morador', 'Minha conta');

  const UserRole(this.label, this.route, this.startTitle);

  final String label;
  final String route;
  final String startTitle;

  static UserRole fromApi(Object? value) => switch (value) {
    'admin' => admin,
    'porteiro' => porter,
    'morador' => resident,
    _ => throw AuthException('Seu perfil não tem acesso ao Portana.'),
  };
}

class AuthSession {
  const AuthSession({
    required this.name,
    required this.email,
    required this.role,
    this.accessToken,
  });

  final String name;
  final String email;
  final UserRole role;
  final String? accessToken;

  bool get isDemo => accessToken == null;
}

class AuthException implements Exception {
  const AuthException(this.message);

  final String message;
}

class AuthService {
  AuthService({required String apiUrl, required this._client})
    : _apiUrl = apiUrl.replaceFirst(RegExp(r'/+$'), '');

  final String _apiUrl;
  final http.Client _client;
  static const _timeout = Duration(seconds: 10);

  Future<AuthSession> signIn(String email, String password) async {
    try {
      final login = await _client
          .post(
            Uri.parse('$_apiUrl/auth/login'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({'email': email.trim(), 'password': password}),
          )
          .timeout(_timeout);
      if (login.statusCode == 401 || login.statusCode == 403) {
        throw const AuthException(
          'E-mail ou senha inválidos. Confira seus dados e tente novamente.',
        );
      }
      if (login.statusCode == 422) {
        throw const AuthException('Confira o e-mail e a senha informados.');
      }
      if (login.statusCode != 200) {
        throw const AuthException('Não foi possível entrar. Tente novamente.');
      }

      final token = _requiredString(_readObject(login), 'access_token');
      final profile = await _client
          .get(
            Uri.parse('$_apiUrl/users/me'),
            headers: {'Authorization': 'Bearer $token'},
          )
          .timeout(_timeout);
      if (profile.statusCode == 401 || profile.statusCode == 403) {
        throw const AuthException('Não foi possível autorizar sua sessão.');
      }
      if (profile.statusCode != 200) {
        throw const AuthException(
          'Não foi possível carregar seu perfil. Tente novamente.',
        );
      }

      final user = _readObject(profile);
      return AuthSession(
        name: _requiredString(user, 'name'),
        email: _requiredString(user, 'email'),
        role: UserRole.fromApi(user['role']),
        accessToken: token,
      );
    } on http.ClientException {
      throw const AuthException(
        'Não foi possível conectar ao Portana. Verifique a conexão e tente novamente.',
      );
    } on TimeoutException {
      throw const AuthException(
        'O Portana demorou para responder. Tente novamente.',
      );
    } on FormatException {
      throw const AuthException('O Portana retornou uma resposta inesperada.');
    }
  }

  Map<String, dynamic> _readObject(http.Response response) {
    final data = jsonDecode(utf8.decode(response.bodyBytes));
    if (data is Map<String, dynamic>) return data;
    throw const FormatException('Expected a JSON object');
  }

  String _requiredString(Map<String, dynamic> data, String key) {
    final value = data[key];
    if (value is String && value.trim().isNotEmpty) return value;
    throw FormatException('Missing $key');
  }
}

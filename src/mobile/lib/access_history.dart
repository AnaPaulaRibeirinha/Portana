import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

class AccessSimulationRequest {
  const AccessSimulationRequest({
    required this.userId,
    required this.accessPoint,
    this.occurredAt,
  });

  final String userId;
  final String accessPoint;
  final DateTime? occurredAt;
}

class AccessSimulationException implements Exception {
  const AccessSimulationException(this.message);

  final String message;
}

class AccessAttempt {
  const AccessAttempt({
    required this.userId,
    required this.accessPoint,
    required this.occurredAt,
    required this.allowed,
    required this.denialReason,
    this.personName,
  });

  factory AccessAttempt.fromJson(Map<String, dynamic> json) {
    return switch (json) {
      {
        'user_id': final String userId,
        'access_point': final String accessPoint,
        'occurred_at': final String occurredAt,
        'authorized_access': final bool allowed,
        'denial_reason': final String denialReason,
        'decision': final String decision,
      } =>
        AccessAttempt(
          userId: userId,
          accessPoint: accessPoint,
          occurredAt: DateTime.parse(occurredAt).toLocal(),
          allowed: allowed,
          denialReason: denialReason == 'none' ? decision : denialReason,
        ),
      _ => throw const FormatException('Invalid access attempt'),
    };
  }

  final String userId;
  final String accessPoint;
  final DateTime occurredAt;
  final bool allowed;
  final String denialReason;
  final String? personName;

  bool get hasKnownUser => userId.isNotEmpty && userId != 'unknown';
}

class AccessHistoryException implements Exception {
  const AccessHistoryException(this.message);

  final String message;
}

class AccessHistoryApi {
  AccessHistoryApi({required String apiUrl, required this._client})
    : _apiUrl = apiUrl.replaceFirst(RegExp(r'/+$'), '');

  final String _apiUrl;
  final http.Client _client;

  Future<AccessAttempt> simulate(
    String accessToken,
    AccessSimulationRequest request,
  ) async {
    const failed = AccessSimulationException(
      'Não foi possível simular o acesso. Confira os dados e tente novamente.',
    );
    try {
      final response = await _client
          .post(
            Uri.parse('$_apiUrl/access-attempts/simulate'),
            headers: {
              'Authorization': 'Bearer $accessToken',
              'Content-Type': 'application/json',
            },
            body: jsonEncode({
              'user_id': request.userId,
              'access_point': request.accessPoint,
              if (request.occurredAt case final at?)
                'occurred_at': at.toIso8601String(),
            }),
          )
          .timeout(const Duration(seconds: 10));
      if (response.statusCode == 401) {
        throw const AccessSimulationException(
          'Sua sessão expirou. Saia e entre novamente.',
        );
      }
      if (response.statusCode == 403) {
        throw const AccessSimulationException(
          'Seu perfil não tem permissão para simular acesso.',
        );
      }
      if (response.statusCode != 201) throw failed;
      final data = jsonDecode(utf8.decode(response.bodyBytes));
      if (data is! Map<String, dynamic>) throw failed;
      return AccessAttempt.fromJson(data);
    } on TimeoutException {
      throw const AccessSimulationException(
        'O Portana demorou para responder. Confira o histórico antes de simular novamente.',
      );
    } on http.ClientException {
      throw failed;
    } on FormatException {
      throw failed;
    }
  }

  Future<List<AccessAttempt>> fetch(String accessToken) async {
    const failed = AccessHistoryException(
      'Não foi possível carregar o histórico.',
    );
    try {
      final response = await _client
          .get(
            Uri.parse('$_apiUrl/access-attempts?limit=50'),
            headers: {'Authorization': 'Bearer $accessToken'},
          )
          .timeout(const Duration(seconds: 10));
      if (response.statusCode == 401) {
        throw const AccessHistoryException(
          'Sua sessão expirou. Saia e entre novamente.',
        );
      }
      if (response.statusCode == 403) {
        throw const AccessHistoryException(
          'Seu perfil não tem permissão para consultar o histórico.',
        );
      }
      if (response.statusCode != 200) throw failed;
      final data = jsonDecode(utf8.decode(response.bodyBytes));
      if (data is! List) throw failed;
      return [
        for (final entry in data)
          if (entry is Map<String, dynamic>)
            AccessAttempt.fromJson(entry)
          else
            throw failed,
      ];
    } on TimeoutException {
      throw failed;
    } on http.ClientException {
      throw failed;
    } on FormatException {
      throw failed;
    }
  }
}

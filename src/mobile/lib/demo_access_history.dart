import 'access_history.dart';

enum DemoHistoryState { ready, empty, error }

class DemoAccessHistory {
  final _startedAt = DateTime.now();
  final _simulations = <AccessAttempt>[];

  static const _mainGate = 'Portão principal';
  static const _garage = 'Garagem';
  static const _serviceEntrance = 'Entrada de serviço';
  static const _people = {
    'USR-003': (
      name: 'Helena Duarte',
      points: [_mainGate, _garage, _serviceEntrance],
    ),
    'USR-004': (name: 'Bruno Alves', points: [_mainGate]),
    'USR-005': (name: 'Camila Rocha', points: [_garage]),
  };

  // TODO: Substituir por usuários e regras de um ambiente de teste da API.
  static const simulationExamples = [
    AccessSimulationRequest(userId: 'USR-003', accessPoint: _mainGate),
    AccessSimulationRequest(userId: 'USR-005', accessPoint: _mainGate),
  ];

  Future<AccessAttempt> simulate(AccessSimulationRequest request) async {
    await Future<void>.delayed(const Duration(milliseconds: 280));
    final id = request.userId.toUpperCase();
    final at = request.occurredAt ?? DateTime.now();
    final person = _people[id];
    final pointAllowed = person?.points.any(
      (point) => point.toLowerCase() == request.accessPoint.toLowerCase(),
    );
    final time = at.hour * 60 + at.minute;
    final outsideHours =
        id == 'USR-004' &&
        (at.weekday > DateTime.friday || time < 8 * 60 || time > 18 * 60);
    final reason = switch (pointAllowed) {
      null => 'user_inactive',
      false => 'access_point_not_allowed',
      true when outsideHours => 'outside_schedule',
      true => 'none',
    };
    final attempt = AccessAttempt(
      userId: id,
      personName: person?.name,
      accessPoint: request.accessPoint,
      occurredAt: at,
      allowed: reason == 'none',
      denialReason: reason,
    );
    _simulations.insert(0, attempt);
    return attempt;
  }

  // TODO: Substituir os exemplos por tentativas de um ambiente de teste da API.
  Future<List<AccessAttempt>> fetch([
    DemoHistoryState state = DemoHistoryState.ready,
  ]) async {
    await Future<void>.delayed(const Duration(milliseconds: 280));
    switch (state) {
      case DemoHistoryState.empty:
        return const [];
      case DemoHistoryState.error:
        throw const AccessHistoryException(
          'Não foi possível carregar o histórico.',
        );
      case DemoHistoryState.ready:
        return [
          ..._simulations,
          AccessAttempt(
            userId: 'USR-003',
            personName: 'Helena Duarte',
            accessPoint: _mainGate,
            occurredAt: _startedAt.subtract(const Duration(minutes: 4)),
            allowed: true,
            denialReason: 'none',
          ),
          AccessAttempt(
            userId: 'USR-004',
            personName: 'Bruno Alves',
            accessPoint: _mainGate,
            occurredAt: _startedAt.subtract(const Duration(minutes: 11)),
            allowed: false,
            denialReason: 'credential_expired',
          ),
          AccessAttempt(
            userId: 'USR-005',
            personName: 'Camila Rocha',
            accessPoint: _garage,
            occurredAt: _startedAt.subtract(const Duration(minutes: 24)),
            allowed: true,
            denialReason: 'none',
          ),
        ]..sort((a, b) => b.occurredAt.compareTo(a.occurredAt));
    }
  }
}

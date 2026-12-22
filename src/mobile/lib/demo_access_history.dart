import 'access_history.dart';

enum DemoHistoryState { ready, empty, error }

class DemoAccessHistory {
  const DemoAccessHistory();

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
        final now = DateTime.now();
        return [
          AccessAttempt(
            userId: 'USR-003',
            personName: 'Helena Duarte',
            accessPoint: 'Portão principal',
            occurredAt: now.subtract(const Duration(minutes: 4)),
            allowed: true,
            denialReason: 'none',
          ),
          AccessAttempt(
            userId: 'USR-004',
            personName: 'Bruno Alves',
            accessPoint: 'Portão principal',
            occurredAt: now.subtract(const Duration(minutes: 11)),
            allowed: false,
            denialReason: 'credential_expired',
          ),
          AccessAttempt(
            userId: 'USR-005',
            personName: 'Camila Rocha',
            accessPoint: 'Garagem',
            occurredAt: now.subtract(const Duration(minutes: 24)),
            allowed: true,
            denialReason: 'none',
          ),
        ];
    }
  }
}

import 'package:material_ui/material_ui.dart';

import 'access_history.dart';
import 'login_art.dart';

class AccessAttemptDetails extends StatelessWidget {
  const AccessAttemptDetails({
    super.key,
    required this.attempt,
    this.isSimulation = false,
  });

  final AccessAttempt attempt;
  final bool isSimulation;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    mainAxisSize: MainAxisSize.min,
    children: [
      PortanaNotice(
        message: attempt.allowed
            ? 'Acesso permitido. A passagem atende às condições de acesso.'
            : 'Acesso recusado. ${_reasonLabel(attempt.denialReason)}',
        allowed: attempt.allowed,
      ),
      const SizedBox(height: 16),
      for (final (label, value) in [
        if (attempt.personName case final name?) ('Pessoa', name),
        if (attempt.hasKnownUser) ('ID do usuário', attempt.userId),
        ('Ponto de acesso', attempt.accessPoint),
        ('Data e hora', accessTimestamp(attempt.occurredAt, useToday: false)),
        if (isSimulation) ('Origem', 'Simulação'),
      ])
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: const TextStyle(
                  fontSize: 12,
                  color: PortanaColors.muted,
                ),
              ),
              Text(value, style: const TextStyle(fontWeight: FontWeight.w700)),
            ],
          ),
        ),
    ],
  );
}

String _two(int part) => part.toString().padLeft(2, '0');

String accessDate(DateTime date) =>
    '${_two(date.day)}/${_two(date.month)}/${date.year}';

String accessTime(int hour, int minute) => '${_two(hour)}:${_two(minute)}';

String accessTimestamp(DateTime timestamp, {bool useToday = true}) {
  final date = useToday && DateUtils.isSameDay(timestamp, DateTime.now())
      ? 'Hoje'
      : accessDate(timestamp);
  return '$date · ${accessTime(timestamp.hour, timestamp.minute)}';
}

String _reasonLabel(String reason) => switch (reason) {
  'credential_not_registered' => 'Credencial não cadastrada.',
  'credential_expired' => 'Credencial expirada.',
  'credential_no_credits' => 'Credencial sem créditos.',
  'user_inactive' => 'Usuário não encontrado ou inativo.',
  'user_without_local' => 'Usuário sem local autorizado.',
  'max_capacity' => 'Capacidade máxima atingida.',
  'anti_passback' => 'Sequência de entrada e saída inválida.',
  'no_active_visit' => 'Sem visita ativa.',
  'local_outside_visit' => 'Local fora da visita autorizada.',
  'access_point_not_allowed' => 'Ponto de acesso não permitido.',
  'outside_schedule' => 'Fora do horário permitido.',
  'fake_plate' => 'Placa sinalizada como falsa.',
  'device_without_port' => 'Dispositivo sem porta associada.',
  _ => 'Motivo não informado.',
};

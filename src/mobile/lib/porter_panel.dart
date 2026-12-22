import 'package:material_ui/material_ui.dart';

import 'access_history.dart';
import 'auth_service.dart';
import 'demo_access_history.dart';
import 'login_art.dart';

class PorterPanel extends StatefulWidget {
  const PorterPanel({
    super.key,
    required this.loadHistory,
    required this.onSignOut,
    this.demo,
  });

  final Future<List<AccessAttempt>> Function() loadHistory;
  final VoidCallback onSignOut;
  final DemoAccessHistory? demo;

  @override
  State<PorterPanel> createState() => _PorterPanelState();
}

class _PorterPanelState extends State<PorterPanel> {
  var _loading = false;
  List<AccessAttempt> _attempts = const [];
  String? _error;

  @override
  void initState() {
    super.initState();
    _refresh();
  }

  Future<void> _refresh([
    DemoHistoryState state = DemoHistoryState.ready,
  ]) async {
    if (_loading) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final attempts =
          await (widget.demo?.fetch(state) ?? widget.loadHistory());
      if (!mounted) return;
      setState(() {
        _attempts = attempts;
        _loading = false;
      });
    } on AccessHistoryException catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Align(
        alignment: Alignment.topCenter,
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 820),
          child: Column(
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 8, 8),
                child: Row(
                  children: [
                    const Expanded(child: PortanaBrand(compact: true)),
                    const Flexible(
                      child: PortanaBadge(
                        icon: Icons.key_outlined,
                        label: 'Porteiro',
                      ),
                    ),
                    IconButton(
                      tooltip: 'Sair',
                      onPressed: widget.onSignOut,
                      icon: const Icon(Icons.logout),
                    ),
                  ],
                ),
              ),
              const Divider(height: 1, color: PortanaColors.line),
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    const Text(
                      'ÁREA DA EQUIPE',
                      style: TextStyle(
                        color: PortanaColors.petrol,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 1.6,
                        fontSize: 12,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Semantics(
                      header: true,
                      child: Text(
                        UserRole.porter.startTitle,
                        style: PortanaColors.display(32),
                      ),
                    ),
                    const SizedBox(height: 8),
                    const Text(
                      'Acompanhe as tentativas mais recentes e consulte os motivos das recusas.',
                      style: TextStyle(color: PortanaColors.muted, height: 1.5),
                    ),
                    const SizedBox(height: 24),
                    Wrap(
                      alignment: WrapAlignment.spaceBetween,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        Semantics(
                          header: true,
                          child: Text(
                            'Tentativas recentes',
                            style: PortanaColors.display(21),
                          ),
                        ),
                        TextButton.icon(
                          style: TextButton.styleFrom(
                            minimumSize: const Size(0, 48),
                          ),
                          onPressed: _loading ? null : _refresh,
                          icon: const Icon(Icons.refresh, size: 18),
                          label: const Text('Atualizar'),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Material(
                      color: Colors.white,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16),
                        side: const BorderSide(color: PortanaColors.line),
                      ),
                      clipBehavior: Clip.antiAlias,
                      child: _history(),
                    ),
                    if (widget.demo != null) ...[
                      const SizedBox(height: 16),
                      ExpansionTile(
                        title: const Text('Estados de demonstração'),
                        childrenPadding: const EdgeInsets.all(12),
                        children: [
                          Wrap(
                            spacing: 8,
                            runSpacing: 8,
                            children: [
                              for (final (state, label) in const [
                                (DemoHistoryState.ready, 'Lista preenchida'),
                                (DemoHistoryState.empty, 'Lista vazia'),
                                (DemoHistoryState.error, 'Erro de atualização'),
                              ])
                                OutlinedButton(
                                  onPressed: _loading
                                      ? null
                                      : () => _refresh(state),
                                  child: Text(label),
                                ),
                            ],
                          ),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    ),
  );

  Widget _history() {
    if (_loading) {
      return Padding(
        padding: const EdgeInsets.all(20),
        child: Semantics(
          liveRegion: true,
          child: const Row(
            children: [
              SizedBox.square(
                dimension: 20,
                child: CircularProgressIndicator(strokeWidth: 2),
              ),
              SizedBox(width: 12),
              Expanded(child: Text('Carregando tentativas…')),
            ],
          ),
        ),
      );
    }
    if (_error case final message?) {
      return Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            PortanaNotice(message: message, allowed: false),
            const SizedBox(height: 12),
            OutlinedButton(
              onPressed: _refresh,
              child: const Text('Tentar novamente'),
            ),
          ],
        ),
      );
    }
    if (_attempts.isEmpty) {
      return Padding(
        padding: const EdgeInsets.all(20),
        child: Semantics(
          liveRegion: true,
          child: const Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Nenhuma tentativa registrada',
                style: TextStyle(fontWeight: FontWeight.w700),
              ),
              SizedBox(height: 6),
              Text(
                'As validações e simulações feitas na portaria aparecem aqui.',
                style: TextStyle(color: PortanaColors.muted),
              ),
            ],
          ),
        ),
      );
    }
    return Column(
      children: [
        for (final (index, attempt) in _attempts.indexed) ...[
          if (index > 0) const Divider(height: 1, color: PortanaColors.line),
          InkWell(
            onTap: () => _showAttempt(attempt),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
              child: Row(
                children: [
                  Container(
                    width: 36,
                    height: 36,
                    decoration: BoxDecoration(
                      color: attempt.allowed
                          ? PortanaColors.mint
                          : const Color(0xfffae9e7),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Icon(
                      attempt.allowed ? Icons.check : Icons.close,
                      size: 18,
                      color: attempt.allowed
                          ? PortanaColors.petrol
                          : PortanaColors.error,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          attempt.personName ??
                              (attempt.hasKnownUser
                                  ? attempt.userId
                                  : 'Pessoa não identificada'),
                          style: const TextStyle(fontWeight: FontWeight.w700),
                        ),
                        Text(
                          attempt.accessPoint,
                          style: const TextStyle(color: PortanaColors.muted),
                        ),
                        const SizedBox(height: 6),
                        Wrap(
                          crossAxisAlignment: WrapCrossAlignment.center,
                          spacing: 8,
                          runSpacing: 4,
                          children: [
                            _AccessStatus(allowed: attempt.allowed),
                            Text(
                              _timestamp(attempt.occurredAt),
                              style: const TextStyle(
                                fontSize: 12,
                                color: PortanaColors.muted,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                  const Icon(Icons.chevron_right, color: PortanaColors.muted),
                ],
              ),
            ),
          ),
        ],
      ],
    );
  }

  void _showAttempt(AccessAttempt attempt) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      builder: (context) => SafeArea(
        top: false,
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisSize: MainAxisSize.min,
            children: [
              Text('Detalhe da tentativa', style: PortanaColors.display(27)),
              const SizedBox(height: 16),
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
                (
                  'Data e hora',
                  _timestamp(attempt.occurredAt, useToday: false),
                ),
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
                      Text(
                        value,
                        style: const TextStyle(fontWeight: FontWeight.w700),
                      ),
                    ],
                  ),
                ),
              OutlinedButton(
                onPressed: () => Navigator.of(context).pop(),
                child: const Text('Fechar'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _AccessStatus extends StatelessWidget {
  const _AccessStatus({required this.allowed});

  final bool allowed;

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: BoxDecoration(
      color: allowed ? PortanaColors.mint : const Color(0xfffae9e7),
      borderRadius: BorderRadius.circular(24),
    ),
    child: Padding(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      child: Text(
        allowed ? 'Permitido' : 'Recusado',
        style: TextStyle(
          fontSize: 12,
          color: allowed ? PortanaColors.petrol : PortanaColors.error,
          fontWeight: FontWeight.w700,
        ),
      ),
    ),
  );
}

String _timestamp(DateTime timestamp, {bool useToday = true}) {
  String two(int part) => part.toString().padLeft(2, '0');
  final date = useToday && DateUtils.isSameDay(timestamp, DateTime.now())
      ? 'Hoje'
      : '${two(timestamp.day)}/${two(timestamp.month)}/${timestamp.year}';
  return '$date · ${two(timestamp.hour)}:${two(timestamp.minute)}';
}

String _reasonLabel(String reason) => switch (reason) {
  'credential_not_registered' => 'Credencial não cadastrada.',
  'credential_expired' => 'Credencial expirada.',
  'credential_no_credits' => 'Credencial sem créditos.',
  'user_inactive' => 'Usuário inativo.',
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

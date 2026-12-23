import 'package:material_ui/material_ui.dart';

import 'access_attempt_details.dart';
import 'access_history.dart';
import 'login_art.dart';

class AccessSimulationPage extends StatefulWidget {
  const AccessSimulationPage({
    super.key,
    required this.simulate,
    required this.onResult,
    this.examples = const [],
  });

  final Future<AccessAttempt> Function(AccessSimulationRequest) simulate;
  final ValueChanged<AccessAttempt> onResult;
  final List<AccessSimulationRequest> examples;

  @override
  State<AccessSimulationPage> createState() => _AccessSimulationPageState();
}

class _AccessSimulationPageState extends State<AccessSimulationPage> {
  final _form = GlobalKey<FormState>();
  final _user = TextEditingController();
  final _point = TextEditingController();
  DateTime? _date;
  TimeOfDay? _time;
  var _loading = false;
  String? _error;

  @override
  void dispose() {
    _user.dispose();
    _point.dispose();
    super.dispose();
  }

  void _clearError() {
    if (_error != null) setState(() => _error = null);
  }

  Future<void> _chooseDate() async {
    FocusScope.of(context).unfocus();
    final date = await showDatePicker(
      context: context,
      initialDate: _date ?? DateTime.now(),
      firstDate: DateTime(1),
      lastDate: DateTime(9999, 12, 31),
      helpText: 'Selecione a data',
      cancelText: 'Cancelar',
      confirmText: 'Confirmar',
    );
    if (!mounted || date == null) return;
    setState(() {
      _date = date;
      _error = null;
    });
  }

  Future<void> _chooseTime() async {
    FocusScope.of(context).unfocus();
    final time = await showTimePicker(
      context: context,
      initialTime: _time ?? TimeOfDay.now(),
      helpText: 'Selecione a hora',
      cancelText: 'Cancelar',
      confirmText: 'Confirmar',
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(context).copyWith(alwaysUse24HourFormat: true),
        child: child!,
      ),
    );
    if (!mounted || time == null) return;
    setState(() {
      _time = time;
      _error = null;
    });
  }

  DateTime? _selectedTimestamp() {
    if (_date == null && _time == null) return null;
    final now = DateTime.now();
    final date = _date ?? now;
    final time = _time ?? TimeOfDay.fromDateTime(now);
    return DateTime(date.year, date.month, date.day, time.hour, time.minute);
  }

  Future<void> _submit() async {
    if (_loading || !_form.currentState!.validate()) return;
    FocusScope.of(context).unfocus();
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final attempt = await widget.simulate(
        AccessSimulationRequest(
          userId: _user.text.trim(),
          accessPoint: _point.text.trim(),
          occurredAt: _selectedTimestamp(),
        ),
      );
      if (!mounted || ModalRoute.of(context)?.isCurrent != true) return;
      widget.onResult(attempt);
    } on AccessSimulationException catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(16),
    children: [
      const _AccessBackButton(),
      Semantics(
        header: true,
        child: Text('Simular acesso', style: PortanaColors.display(32)),
      ),
      const SizedBox(height: 8),
      const Text(
        'Teste a regra de um usuário. Nenhuma porta será acionada.',
        style: TextStyle(color: PortanaColors.muted, height: 1.5),
      ),
      const SizedBox(height: 24),
      _AccessCard(
        child: Form(
          key: _form,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (widget.examples.isNotEmpty) ...[
                const Text(
                  'Exemplos de demonstração',
                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    for (final example in widget.examples)
                      OutlinedButton(
                        onPressed: _loading
                            ? null
                            : () {
                                _user.text = example.userId;
                                _point.text = example.accessPoint;
                                _clearError();
                              },
                        child: Text(example.userId),
                      ),
                  ],
                ),
                const SizedBox(height: 16),
              ],
              TextFormField(
                controller: _user,
                enabled: !_loading,
                textInputAction: TextInputAction.next,
                autocorrect: false,
                decoration: const InputDecoration(labelText: 'ID do usuário'),
                onChanged: (_) => _clearError(),
                validator: (value) => value == null || value.trim().isEmpty
                    ? 'Informe o ID do usuário.'
                    : null,
              ),
              const SizedBox(height: 16),
              TextFormField(
                controller: _point,
                enabled: !_loading,
                textInputAction: TextInputAction.done,
                decoration: const InputDecoration(labelText: 'Ponto de acesso'),
                onChanged: (_) => _clearError(),
                onFieldSubmitted: (_) => _submit(),
                validator: (value) => value == null || value.trim().isEmpty
                    ? 'Informe o ponto de acesso.'
                    : null,
              ),
              const SizedBox(height: 16),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  OutlinedButton.icon(
                    onPressed: _loading ? null : _chooseDate,
                    icon: const Icon(Icons.calendar_today_outlined, size: 18),
                    label: Text(
                      _date == null ? 'Data (opcional)' : accessDate(_date!),
                    ),
                  ),
                  OutlinedButton.icon(
                    onPressed: _loading ? null : _chooseTime,
                    icon: const Icon(Icons.schedule, size: 18),
                    label: Text(
                      _time == null
                          ? 'Hora (opcional)'
                          : accessTime(_time!.hour, _time!.minute),
                    ),
                  ),
                ],
              ),
              if (_date != null || _time != null)
                TextButton(
                  onPressed: _loading
                      ? null
                      : () => setState(() {
                          _date = null;
                          _time = null;
                          _error = null;
                        }),
                  child: const Text('Usar data e hora atuais'),
                ),
              const SizedBox(height: 16),
              const PortanaNotice(
                message: 'A tentativa será registrada no histórico do painel.',
                allowed: true,
              ),
              if (_error case final error?) ...[
                const SizedBox(height: 12),
                PortanaNotice(message: error, allowed: false),
              ],
              const SizedBox(height: 16),
              FilledButton.icon(
                onPressed: _loading ? null : _submit,
                icon: _loading
                    ? const SizedBox.square(
                        dimension: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.play_arrow_outlined),
                label: Semantics(
                  liveRegion: _loading,
                  child: Text(_loading ? 'Simulando…' : 'Simular'),
                ),
              ),
            ],
          ),
        ),
      ),
    ],
  );
}

class AccessSimulationResultPage extends StatelessWidget {
  const AccessSimulationResultPage({
    super.key,
    required this.attempt,
    required this.onSimulateAgain,
    required this.onPanel,
  });

  final AccessAttempt attempt;
  final VoidCallback onSimulateAgain;
  final VoidCallback onPanel;

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(16),
    children: [
      const _AccessBackButton(),
      Semantics(
        header: true,
        child: Text('Resultado da simulação', style: PortanaColors.display(32)),
      ),
      const SizedBox(height: 8),
      const Text(
        'A tentativa foi registrada no histórico do painel.',
        style: TextStyle(color: PortanaColors.muted, height: 1.5),
      ),
      const SizedBox(height: 24),
      _AccessCard(
        child: AccessAttemptDetails(attempt: attempt, isSimulation: true),
      ),
      const SizedBox(height: 16),
      OutlinedButton(
        onPressed: onSimulateAgain,
        child: const Text('Simular outra'),
      ),
      const SizedBox(height: 8),
      FilledButton(onPressed: onPanel, child: const Text('Voltar ao painel')),
    ],
  );
}

class _AccessBackButton extends StatelessWidget {
  const _AccessBackButton();

  @override
  Widget build(BuildContext context) => Align(
    alignment: Alignment.centerLeft,
    child: TextButton.icon(
      style: TextButton.styleFrom(minimumSize: const Size(0, 48)),
      onPressed: () => Navigator.of(context).maybePop(),
      icon: const Icon(Icons.arrow_back, size: 18),
      label: const Text('Voltar'),
    ),
  );
}

class _AccessCard extends StatelessWidget {
  const _AccessCard({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(16),
      border: Border.all(color: PortanaColors.line),
    ),
    child: Padding(padding: const EdgeInsets.all(16), child: child),
  );
}

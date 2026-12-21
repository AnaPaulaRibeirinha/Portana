import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import 'auth_service.dart';
import 'demo_auth.dart';
import 'login_art.dart';

class LoginPage extends StatefulWidget {
  const LoginPage({
    super.key,
    required this.auth,
    required this.onSignedIn,
    this.demo,
  });

  final AuthService auth;
  final DemoAuth? demo;
  final void Function(BuildContext, AuthSession) onSignedIn;

  @override
  State<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final _form = GlobalKey<FormState>();
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _showPassword = false;
  bool _loading = false;
  String? _error;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  void _clearError(String _) {
    if (_error != null) setState(() => _error = null);
  }

  Future<void> _submit() async {
    if (_loading || !_form.currentState!.validate()) return;
    FocusScope.of(context).unfocus();
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final session = await widget.auth.signIn(_email.text, _password.text);
      if (!mounted) return;
      TextInput.finishAutofillContext();
      widget.onSignedIn(context, session);
    } on AuthException catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  Widget _formColumn(bool wide) {
    final demo = widget.demo;
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 400),
        child: Padding(
          padding: EdgeInsets.symmetric(vertical: wide ? 48 : 40),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Align(
                alignment: Alignment.centerLeft,
                child: PortanaBadge(
                  icon: Icons.verified_user_outlined,
                  label: 'CONTROLE DE ACESSO',
                ),
              ),
              const SizedBox(height: 24),
              Semantics(
                header: true,
                child: Text(
                  'Bem-vindo ao Portana',
                  style: PortanaColors.display(wide ? 48 : 32),
                ),
              ),
              const SizedBox(height: 12),
              const Text(
                'Entre na sua conta para acessar o painel.',
                style: TextStyle(
                  fontSize: 16,
                  color: PortanaColors.muted,
                  height: 1.5,
                ),
              ),
              const SizedBox(height: 32),
              AutofillGroup(
                onDisposeAction: AutofillContextAction.cancel,
                child: Form(
                  key: _form,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const _FieldLabel('E-mail'),
                      TextFormField(
                        controller: _email,
                        enabled: !_loading,
                        keyboardType: TextInputType.emailAddress,
                        textInputAction: TextInputAction.next,
                        autofillHints: const [
                          AutofillHints.username,
                          AutofillHints.email,
                        ],
                        autocorrect: false,
                        onChanged: _clearError,
                        validator: (value) {
                          final email = value?.trim() ?? '';
                          if (email.isEmpty) return 'Informe seu e-mail.';
                          if (email.runes.length < 3 ||
                              email.runes.length > 255) {
                            return 'Informe um e-mail válido.';
                          }
                          return null;
                        },
                        decoration: const InputDecoration(
                          hintText: 'seu@email.com',
                          prefixIcon: Icon(Icons.mail_outline, size: 19),
                        ),
                      ),
                      const SizedBox(height: 16),
                      const _FieldLabel('Senha'),
                      TextFormField(
                        controller: _password,
                        enabled: !_loading,
                        obscureText: !_showPassword,
                        autocorrect: false,
                        enableSuggestions: false,
                        textInputAction: TextInputAction.done,
                        autofillHints: const [AutofillHints.password],
                        onChanged: _clearError,
                        onFieldSubmitted: (_) => _submit(),
                        validator: (value) {
                          if (value == null || value.isEmpty) {
                            return 'Informe sua senha.';
                          }
                          if (value.runes.length < 8 ||
                              value.runes.length > 128) {
                            return 'Use uma senha de 8 a 128 caracteres.';
                          }
                          return null;
                        },
                        decoration: InputDecoration(
                          hintText: 'Digite sua senha',
                          prefixIcon: const Icon(Icons.lock_outline, size: 19),
                          suffixIcon: IconButton(
                            tooltip: _showPassword
                                ? 'Ocultar senha'
                                : 'Mostrar senha',
                            onPressed: _loading
                                ? null
                                : () => setState(
                                    () => _showPassword = !_showPassword,
                                  ),
                            icon: Icon(
                              _showPassword
                                  ? Icons.visibility_off_outlined
                                  : Icons.visibility_outlined,
                              size: 19,
                            ),
                          ),
                        ),
                      ),
                      if (_error case final error?) ...[
                        const SizedBox(height: 16),
                        PortanaNotice(message: error, allowed: false),
                      ],
                      const SizedBox(height: 20),
                      FilledButton(
                        onPressed: _loading ? null : _submit,
                        child: Semantics(
                          liveRegion: _loading,
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Flexible(
                                child: Text(_loading ? 'Entrando…' : 'Entrar'),
                              ),
                              const SizedBox(width: 8),
                              if (_loading)
                                const SizedBox.square(
                                  dimension: 16,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2,
                                  ),
                                )
                              else
                                const Icon(Icons.arrow_forward, size: 18),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              if (demo != null) ...[
                const SizedBox(height: 32),
                const Row(
                  children: [
                    Expanded(child: Divider(color: PortanaColors.line)),
                    Flexible(
                      flex: 3,
                      child: Padding(
                        padding: EdgeInsets.symmetric(horizontal: 12),
                        child: Text(
                          'MODO DEMONSTRAÇÃO',
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            color: PortanaColors.muted,
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 1.2,
                          ),
                        ),
                      ),
                    ),
                    Expanded(child: Divider(color: PortanaColors.line)),
                  ],
                ),
                const SizedBox(height: 12),
                const Text(
                  'Escolha um perfil para explorar sem senha.',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: PortanaColors.muted, fontSize: 14),
                ),
                const SizedBox(height: 12),
                Wrap(
                  alignment: WrapAlignment.center,
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    for (final role in UserRole.values)
                      OutlinedButton.icon(
                        style: OutlinedButton.styleFrom(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 8,
                            vertical: 8,
                          ),
                        ),
                        onPressed: _loading
                            ? null
                            : () =>
                                  widget.onSignedIn(context, demo.signIn(role)),
                        icon: Icon(roleIcon(role), size: 16),
                        label: Text(role.label),
                      ),
                  ],
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final wide = constraints.maxWidth >= 840;
            final horizontal = wide
                ? (constraints.maxWidth * .055).clamp(32.0, 112.0)
                : constraints.maxWidth >= 520
                ? 48.0
                : 24.0;
            return Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1920),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Expanded(
                      flex: wide ? 48 : 100,
                      child: SingleChildScrollView(
                        keyboardDismissBehavior:
                            ScrollViewKeyboardDismissBehavior.onDrag,
                        child: ConstrainedBox(
                          constraints: BoxConstraints(
                            minHeight: constraints.maxHeight,
                          ),
                          child: Padding(
                            padding: EdgeInsets.symmetric(
                              horizontal: horizontal,
                              vertical: wide ? 40 : 24,
                            ),
                            child: Column(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                const PortanaBrand(),
                                _formColumn(wide),
                                _footer(),
                              ],
                            ),
                          ),
                        ),
                      ),
                    ),
                    if (wide) const Expanded(flex: 52, child: LoginArt()),
                  ],
                ),
              ),
            );
          },
        ),
      ),
    );
  }

  Widget _footer() => Column(
    children: [
      const Divider(height: 1, color: PortanaColors.line),
      const SizedBox(height: 16),
      Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Flexible(
            child: Text(
              '© ${DateTime.now().year} Portana',
              style: const TextStyle(color: PortanaColors.muted, fontSize: 14),
            ),
          ),
          if (widget.demo != null)
            const Flexible(
              child: Text(
                'Protótipo demonstrativo',
                textAlign: TextAlign.end,
                style: TextStyle(color: PortanaColors.muted, fontSize: 14),
              ),
            ),
        ],
      ),
    ],
  );
}

class _FieldLabel extends StatelessWidget {
  const _FieldLabel(this.text);

  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Text(
      text,
      style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w700),
    ),
  );
}

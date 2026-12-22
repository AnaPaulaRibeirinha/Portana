import 'package:material_ui/material_ui.dart';

import 'auth_service.dart';
import 'login_art.dart';

class SessionPage extends StatelessWidget {
  const SessionPage({
    super.key,
    required this.session,
    required this.onSignOut,
    this.showHeader = true,
  });

  final AuthSession session;
  final VoidCallback onSignOut;
  final bool showHeader;

  @override
  Widget build(BuildContext context) {
    final role = session.role;
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 560),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (showHeader) ...[
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Flexible(child: PortanaBrand(compact: true)),
                        const SizedBox(width: 12),
                        Flexible(
                          child: PortanaBadge(
                            icon: roleIcon(role),
                            label: role.label,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 32),
                  ],
                  Text('Minha conta', style: PortanaColors.display(32)),
                  const SizedBox(height: 16),
                  PortanaNotice(
                    message: session.isDemo
                        ? 'Sessão de demonstração iniciada.'
                        : 'Acesso permitido.',
                    allowed: true,
                  ),
                  const SizedBox(height: 16),
                  DecoratedBox(
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: PortanaColors.line),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(20),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(session.name, style: PortanaColors.display(20)),
                          const SizedBox(height: 6),
                          Text(
                            session.email,
                            style: const TextStyle(color: PortanaColors.muted),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),
                  OutlinedButton.icon(
                    onPressed: onSignOut,
                    icon: const Icon(Icons.logout, size: 18),
                    label: const Text('Sair'),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

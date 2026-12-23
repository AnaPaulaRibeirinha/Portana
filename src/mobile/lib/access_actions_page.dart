import 'package:material_ui/material_ui.dart';

import 'login_art.dart';

class AccessActionsPage extends StatelessWidget {
  const AccessActionsPage({
    super.key,
    required this.isAdmin,
    required this.onSimulate,
  });

  final bool isAdmin;
  final VoidCallback onSimulate;

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(16),
    children: [
      const Text(
        'ÁREA DA EQUIPE',
        style: TextStyle(
          color: PortanaColors.petrol,
          fontSize: 12,
          fontWeight: FontWeight.w700,
          letterSpacing: 1.6,
        ),
      ),
      const SizedBox(height: 8),
      Semantics(
        header: true,
        child: Text('Acessos', style: PortanaColors.display(32)),
      ),
      const SizedBox(height: 8),
      const Text(
        'Valide passagens, teste permissões e gerencie credenciais.',
        style: TextStyle(color: PortanaColors.muted, height: 1.5),
      ),
      const SizedBox(height: 24),
      for (final (title, hint, icon, action) in [
        (
          'Validar acesso',
          'Verifique uma credencial e registre a passagem.',
          Icons.verified_user_outlined,
          null,
        ),
        (
          'Simular acesso',
          'Teste uma regra para um usuário e ponto de acesso.',
          Icons.play_arrow_outlined,
          onSimulate,
        ),
        (
          'Configurar regra de acesso',
          'Defina dias, horários e pontos permitidos.',
          Icons.schedule,
          null,
        ),
        (
          'Emitir credencial',
          'Vincule uma nova credencial a um usuário.',
          Icons.credit_card,
          null,
        ),
        (
          'Consultar credencial',
          'Confira os dados de uma credencial pelo ID.',
          Icons.search,
          null,
        ),
        if (isAdmin)
          (
            'Novo usuário',
            'Cadastre uma pessoa e defina seu perfil.',
            Icons.person_add_outlined,
            null,
          ),
      ])
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Material(
            color: Colors.white,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(16),
              side: const BorderSide(color: PortanaColors.line),
            ),
            clipBehavior: Clip.antiAlias,
            child: ListTile(
              enabled: action != null,
              onTap: action,
              contentPadding: const EdgeInsets.symmetric(
                horizontal: 14,
                vertical: 6,
              ),
              leading: DecoratedBox(
                decoration: BoxDecoration(
                  color: PortanaColors.mint,
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Padding(
                  padding: const EdgeInsets.all(10),
                  child: Icon(icon, size: 20, color: PortanaColors.petrol),
                ),
              ),
              title: Text(
                title,
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
              subtitle: Text(hint),
              trailing: action == null ? null : const Icon(Icons.chevron_right),
            ),
          ),
        ),
    ],
  );
}

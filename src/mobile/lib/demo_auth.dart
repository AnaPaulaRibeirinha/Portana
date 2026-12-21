import 'auth_service.dart';

class DemoAuth {
  const DemoAuth();

  // TODO: Remover os perfis fictícios quando a validação usar contas de teste da API.
  AuthSession signIn(UserRole role) {
    final (name, email) = switch (role) {
      UserRole.admin => ('Marina Costa', 'marina@portana.exemplo'),
      UserRole.porter => ('Rafael Lima', 'rafael@portana.exemplo'),
      UserRole.resident => ('Helena Duarte', 'helena@portana.exemplo'),
    };
    return AuthSession(name: name, email: email, role: role);
  }
}

import 'package:material_ui/material_ui.dart';

import 'auth_service.dart';
import 'login_art.dart';
import 'session_page.dart';

enum _TeamTab {
  panel('Painel', '', Icons.dashboard_outlined),
  access('Acessos', '/acessos', Icons.key_outlined),
  account('Conta', '/conta', Icons.person_outline);

  const _TeamTab(this.label, this.path, this.icon);

  final String label;
  final String path;
  final IconData icon;
}

class TeamPage extends StatefulWidget {
  const TeamPage({
    super.key,
    required this.session,
    required this.onSignOut,
    this.panel,
  });

  final AuthSession session;
  final VoidCallback onSignOut;
  final Widget? panel;

  @override
  State<TeamPage> createState() => _TeamPageState();
}

class _TeamPageState extends State<TeamPage> {
  final _navigator = GlobalKey<NavigatorState>();
  var _selected = _TeamTab.panel;

  void _select(_TeamTab tab) {
    if (_selected == tab) return;
    setState(() => _selected = tab);
  }

  MaterialPage<void> _route(_TeamTab tab, Widget child) => MaterialPage<void>(
    key: ValueKey(tab),
    name: '${widget.session.role.route}${tab.path}',
    child: ColoredBox(color: PortanaColors.paper, child: child),
  );

  @override
  Widget build(BuildContext context) {
    final role = widget.session.role;
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 788),
                  child: Row(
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
                ),
              ),
            ),
            const Divider(height: 1, color: PortanaColors.line),
            Expanded(
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 820),
                  child: NavigatorPopHandler<void>(
                    onPopWithResult: (_) =>
                        _navigator.currentState?.pop<void>(),
                    child: Navigator(
                      key: _navigator,
                      pages: [
                        _route(
                          _TeamTab.panel,
                          widget.panel ??
                              _TeamTabContent(title: role.startTitle),
                        ),
                        if (_selected == _TeamTab.access)
                          _route(
                            _TeamTab.access,
                            const _TeamTabContent(title: 'Acessos'),
                          ),
                        if (_selected == _TeamTab.account)
                          _route(
                            _TeamTab.account,
                            SessionPage(
                              session: widget.session,
                              onSignOut: widget.onSignOut,
                              showHeader: false,
                            ),
                          ),
                      ],
                      onDidRemovePage: (page) {
                        if (_selected != _TeamTab.panel &&
                            page.key == ValueKey(_selected)) {
                          _select(_TeamTab.panel);
                        }
                      },
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
      bottomNavigationBar: DecoratedBox(
        decoration: const BoxDecoration(
          color: Colors.white,
          border: Border(top: BorderSide(color: PortanaColors.line)),
        ),
        child: Center(
          heightFactor: 1,
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 660),
            child: NavigationBar(
              selectedIndex: _selected.index,
              onDestinationSelected: (index) => _select(_TeamTab.values[index]),
              height: 68,
              elevation: 0,
              backgroundColor: Colors.white,
              indicatorColor: PortanaColors.mint,
              destinations: [
                for (final tab in _TeamTab.values)
                  NavigationDestination(icon: Icon(tab.icon), label: tab.label),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _TeamTabContent extends StatelessWidget {
  const _TeamTabContent({required this.title});

  final String title;

  @override
  Widget build(BuildContext context) => SingleChildScrollView(
    padding: const EdgeInsets.all(16),
    child: Semantics(
      header: true,
      child: Text(title, style: PortanaColors.display(32)),
    ),
  );
}

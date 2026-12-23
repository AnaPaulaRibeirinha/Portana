import 'package:material_ui/material_ui.dart';

import 'access_actions_page.dart';
import 'access_history.dart';
import 'access_simulation_page.dart';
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
    required this.simulate,
    this.simulationExamples = const [],
    this.panelBuilder,
  });

  final AuthSession session;
  final VoidCallback onSignOut;
  final Future<AccessAttempt> Function(AccessSimulationRequest) simulate;
  final List<AccessSimulationRequest> simulationExamples;
  final Widget Function(int historyVersion)? panelBuilder;

  @override
  State<TeamPage> createState() => _TeamPageState();
}

class _TeamPageState extends State<TeamPage> {
  final _navigator = GlobalKey<NavigatorState>();
  var _selected = _TeamTab.panel;
  var _historyVersion = 0;

  void _select(_TeamTab tab) {
    if (_selected == tab) return;
    setState(() => _selected = tab);
  }

  MaterialPage<void> _route(_TeamTab tab, Widget child) => MaterialPage<void>(
    key: ValueKey(tab),
    name: '${widget.session.role.route}${tab.path}',
    child: Material(color: PortanaColors.paper, child: child),
  );

  String get _simulationPath => '${widget.session.role.route}/acessos/simular';

  MaterialPageRoute<void> _simulationRoute() => MaterialPageRoute<void>(
    settings: RouteSettings(name: _simulationPath),
    builder: (_) => Material(
      color: PortanaColors.paper,
      child: AccessSimulationPage(
        examples: widget.simulationExamples,
        simulate: (request) async {
          final result = await widget.simulate(request);
          if (mounted) setState(() => _historyVersion++);
          return result;
        },
        onResult: _showSimulationResult,
      ),
    ),
  );

  void _showSimulationResult(AccessAttempt result) {
    final navigator = _navigator.currentState!;
    navigator.pushReplacement<void, void>(
      MaterialPageRoute<void>(
        settings: RouteSettings(name: '$_simulationPath/resultado'),
        builder: (_) => Material(
          color: PortanaColors.paper,
          child: AccessSimulationResultPage(
            attempt: result,
            onSimulateAgain: () =>
                navigator.pushReplacement<void, void>(_simulationRoute()),
            onPanel: () => _select(_TeamTab.panel),
          ),
        ),
      ),
    );
  }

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
                          widget.panelBuilder?.call(_historyVersion) ??
                              _TeamTabContent(title: role.startTitle),
                        ),
                        if (_selected == _TeamTab.access)
                          _route(
                            _TeamTab.access,
                            AccessActionsPage(
                              isAdmin: role == UserRole.admin,
                              onSimulate: () => _navigator.currentState!
                                  .push<void>(_simulationRoute()),
                            ),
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

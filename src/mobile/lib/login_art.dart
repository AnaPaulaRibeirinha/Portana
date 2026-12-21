import 'package:material_ui/material_ui.dart';

import 'auth_service.dart';

abstract final class PortanaColors {
  static const paper = Color(0xfff8f9f5);
  static const ink = Color(0xff172c2b);
  static const muted = Color(0xff4d6260);
  static const petrol = Color(0xff174d4b);
  static const line = Color(0xffd6e1db);
  static const mint = Color(0xffe6f1eb);
  static const error = Color(0xff932f30);

  static TextStyle display(double size) => TextStyle(
    color: ink,
    fontWeight: FontWeight.w800,
    fontSize: size,
    letterSpacing: -.045 * size,
    height: 1.12,
  );
}

IconData roleIcon(UserRole role) => switch (role) {
  UserRole.admin => Icons.verified_user_outlined,
  UserRole.porter => Icons.key_outlined,
  UserRole.resident => Icons.home_outlined,
};

class PortanaBrand extends StatelessWidget {
  const PortanaBrand({super.key, this.compact = false});

  final bool compact;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: 'Portana',
      excludeSemantics: true,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: compact ? 36 : 44,
            height: compact ? 36 : 44,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: PortanaColors.petrol,
              borderRadius: BorderRadius.circular(compact ? 10 : 12),
            ),
            child: CustomPaint(
              size: Size.square(compact ? 21 : 25),
              painter: const _DoorMark(),
            ),
          ),
          const SizedBox(width: 12),
          Flexible(
            child: Text.rich(
              const TextSpan(
                children: [
                  TextSpan(text: 'portana'),
                  TextSpan(
                    text: '.',
                    style: TextStyle(color: Color(0xff427b66)),
                  ),
                ],
              ),
              style: PortanaColors.display(compact ? 23 : 27),
            ),
          ),
        ],
      ),
    );
  }
}

class _DoorMark extends CustomPainter {
  const _DoorMark();

  @override
  void paint(Canvas canvas, Size size) {
    canvas.scale(size.width / 24, size.height / 24);
    final outline = Path()
      ..moveTo(4, 21)
      ..lineTo(4, 5)
      ..lineTo(19, 3)
      ..lineTo(19, 21)
      ..moveTo(4, 21)
      ..lineTo(21, 21)
      ..moveTo(8, 21)
      ..lineTo(8, 8)
      ..lineTo(15, 7)
      ..lineTo(15, 21);
    final stroke = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.7
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;
    canvas.drawPath(outline, stroke);
    canvas.drawCircle(const Offset(13, 14), .85, Paint()..color = Colors.white);
  }

  @override
  bool shouldRepaint(_DoorMark oldDelegate) => false;
}

class PortanaBadge extends StatelessWidget {
  const PortanaBadge({super.key, required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
    decoration: BoxDecoration(
      color: const Color(0xffedf4ee),
      borderRadius: BorderRadius.circular(24),
      border: Border.all(color: const Color(0xffccdcd3)),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 15, color: PortanaColors.petrol),
        const SizedBox(width: 8),
        Flexible(
          child: Text(
            label,
            style: const TextStyle(
              color: PortanaColors.petrol,
              fontSize: 12,
              fontWeight: FontWeight.w700,
              letterSpacing: 1.15,
            ),
          ),
        ),
      ],
    ),
  );
}

class PortanaNotice extends StatelessWidget {
  const PortanaNotice({
    super.key,
    required this.message,
    required this.allowed,
  });

  final String message;
  final bool allowed;

  @override
  Widget build(BuildContext context) {
    final color = allowed ? PortanaColors.petrol : PortanaColors.error;
    return Semantics(
      liveRegion: true,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        decoration: BoxDecoration(
          color: allowed ? PortanaColors.mint : const Color(0xffffeeee),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              allowed ? Icons.check_circle_outline : Icons.info_outline,
              size: 18,
              color: color,
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                message,
                style: TextStyle(color: color, fontSize: 14, height: 1.35),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class LoginArt extends StatelessWidget {
  const LoginArt({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.fromLTRB(0, 20, 20, 20),
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: const Color(0xffe6f0e9),
        borderRadius: BorderRadius.circular(28),
        border: Border.all(color: const Color(0xffcbded3)),
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final padding = (constraints.maxWidth * .075).clamp(26.0, 72.0);
          final headlineSize = (constraints.maxWidth * .082).clamp(32.0, 64.0);
          return SingleChildScrollView(
            child: ConstrainedBox(
              constraints: BoxConstraints(minHeight: constraints.maxHeight),
              child: Padding(
                padding: EdgeInsets.symmetric(
                  horizontal: padding,
                  vertical: 32,
                ),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Row(
                      children: [
                        Icon(Icons.circle, size: 8, color: Color(0xff4c846e)),
                        SizedBox(width: 8),
                        Flexible(
                          child: Text(
                            'GESTÃO DE PORTARIA',
                            style: TextStyle(
                              color: PortanaColors.petrol,
                              fontSize: 12,
                              fontWeight: FontWeight.w700,
                              letterSpacing: 1.4,
                            ),
                          ),
                        ),
                      ],
                    ),
                    Center(
                      child: Padding(
                        padding: const EdgeInsets.symmetric(vertical: 20),
                        child: ConstrainedBox(
                          constraints: const BoxConstraints(maxWidth: 580),
                          child: const _GateIllustration(),
                        ),
                      ),
                    ),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Divider(height: 1, color: Color(0xffbbd2c5)),
                        const SizedBox(height: 24),
                        Text(
                          'Cada acesso,\nsob controle.',
                          style: PortanaColors.display(headlineSize).copyWith(
                            color: const Color(0xff164440),
                            height: 1.02,
                          ),
                        ),
                        const SizedBox(height: 16),
                        ConstrainedBox(
                          constraints: const BoxConstraints(maxWidth: 350),
                          child: const Text(
                            'Valide passagens, gerencie permissões e acompanhe o que acontece na portaria.',
                            style: TextStyle(
                              color: Color(0xff345c52),
                              fontSize: 16,
                              height: 1.5,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}

class _GateIllustration extends StatelessWidget {
  const _GateIllustration();

  @override
  Widget build(BuildContext context) => AspectRatio(
    aspectRatio: 600 / 440,
    child: Stack(
      alignment: const Alignment(.94, .08),
      children: [
        Positioned.fill(
          child: Image.asset(
            'assets/login_gate.png',
            fit: BoxFit.contain,
            semanticLabel: 'Ilustração de um portão com leitor de credencial',
          ),
        ),
        Positioned(
          right: 8,
          left: 8,
          child: Align(
            alignment: Alignment.centerRight,
            child: ExcludeSemantics(
              child: Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 10,
                ),
                decoration: BoxDecoration(
                  color: const Color(0xfff8fcf9),
                  border: Border.all(color: const Color(0xffc8ded2)),
                  borderRadius: BorderRadius.circular(12),
                  boxShadow: const [
                    BoxShadow(
                      color: Color(0x19215345),
                      blurRadius: 28,
                      offset: Offset(0, 8),
                    ),
                  ],
                ),
                child: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    CircleAvatar(
                      radius: 16,
                      backgroundColor: Color(0xffe1f3e7),
                      foregroundColor: Color(0xff225d3f),
                      child: Icon(Icons.check, size: 17),
                    ),
                    SizedBox(width: 10),
                    Flexible(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(
                            'Acesso permitido',
                            style: TextStyle(
                              color: PortanaColors.petrol,
                              fontSize: 14,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          Text(
                            'Portão principal',
                            style: TextStyle(
                              color: PortanaColors.muted,
                              fontSize: 14,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ],
    ),
  );
}

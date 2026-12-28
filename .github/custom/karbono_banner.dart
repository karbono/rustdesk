import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_hbb/common.dart';
import 'package:flutter_svg/flutter_svg.dart';

/// Official Karbono Remoto branding banner shown in custom homelab builds.
class KarbonoBanner extends StatelessWidget {
  final bool compact;

  const KarbonoBanner({Key? key, this.compact = true}) : super(key: key);

  static const String _portalUrl = 'https://app.karbono.es/remoto';
  static const String _serverHost = 'rd.karbono.es';

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final bg = isDark ? const Color(0xFF12303A) : const Color(0xFFEFF6FF);
    final border = isDark ? const Color(0xFF28525D) : const Color(0xFFBFDBFE);
    final fg = isDark ? const Color(0xFFF1F5F9) : const Color(0xFF0F172A);
    final accent = isDark ? const Color(0xFF86EED1) : const Color(0xFF0F766E);
    final muted = isDark ? const Color(0xFF94A3B8) : const Color(0xFF475569);

    return Material(
      color: Colors.transparent,
      child: InkWell(
        borderRadius: BorderRadius.circular(10),
        onTap: () async {
          try {
            await Clipboard.setData(const ClipboardData(text: _portalUrl));
            showToast(translate('Copied'));
          } catch (_) {}
        },
        child: Container(
          width: double.infinity,
          margin: compact
              ? const EdgeInsets.fromLTRB(10, 8, 10, 6)
              : const EdgeInsets.only(bottom: 12),
          padding: EdgeInsets.symmetric(
            horizontal: compact ? 8 : 12,
            vertical: compact ? 7 : 10,
          ),
          decoration: BoxDecoration(
            color: bg,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: border, width: 1),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              SvgPicture.asset(
                'assets/icon.svg',
                width: compact ? 24 : 30,
                height: compact ? 24 : 30,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      'Karbono Remoto',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: compact ? 12 : 14,
                        fontWeight: FontWeight.w700,
                        color: fg,
                        height: 1.15,
                      ),
                    ),
                    Text(
                      compact
                          ? 'Oficial · $_serverHost'
                          : 'Cliente oficial · $_serverHost · $_portalUrl',
                      maxLines: compact ? 1 : 2,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: compact ? 10 : 12,
                        fontWeight: FontWeight.w500,
                        color: compact ? accent : muted,
                        height: 1.2,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

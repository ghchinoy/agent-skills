// Reference: Accessibility Utilities (Reduce Motion, High Contrast),
// Duplicate-Free Semantics + Tooltip, and Keyboard-Focusable Custom Controls.

import 'package:flutter/material.dart';

/// Returns [Duration.zero] when the OS "Reduce Motion" / "Disable Animations"
/// accessibility setting is active, otherwise returns [normal].
Duration adaptiveDuration(BuildContext context, Duration normal) {
  return MediaQuery.disableAnimationsOf(context) ? Duration.zero : normal;
}

/// Returns true when the OS "Increase Contrast" / "High Contrast" setting is active.
bool isHighContrast(BuildContext context) {
  return MediaQuery.highContrastOf(context);
}

/// Example accessible, keyboard-focusable icon control that:
/// - Exposes a single, non-duplicated VoiceOver/TalkBack semantics node
///   (`excludeSemantics: true` prevents Tooltip from emitting a second node).
/// - Participates in `Tab` / `Shift-Tab` focus traversal via `FocusableActionDetector`.
/// - Activates via `Space` / `Enter` (`ActivateIntent`).
/// - Renders a visible focus ring and High Contrast border fallback.
/// - Respects Reduce Motion via `adaptiveDuration`.
class AccessibleIconAction extends StatefulWidget {
  final IconData icon;
  final String label;
  final VoidCallback onPressed;

  const AccessibleIconAction({
    super.key,
    required this.icon,
    required this.label,
    required this.onPressed,
  });

  @override
  State<AccessibleIconAction> createState() => _AccessibleIconActionState();
}

class _AccessibleIconActionState extends State<AccessibleIconAction> {
  bool _focused = false;
  bool _hovered = false;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final highContrast = isHighContrast(context);

    return Semantics(
      button: true,
      label: widget.label,
      onTap: widget.onPressed,
      excludeSemantics: true, // Prevents duplicate label node from Tooltip below
      child: FocusableActionDetector(
        mouseCursor: SystemMouseCursors.click,
        onShowFocusHighlight: (v) {
          if (_focused != v) setState(() => _focused = v);
        },
        onShowHoverHighlight: (v) {
          if (_hovered != v) setState(() => _hovered = v);
        },
        actions: <Type, Action<Intent>>{
          ActivateIntent: CallbackAction<ActivateIntent>(
            onInvoke: (_) {
              widget.onPressed();
              return null;
            },
          ),
        },
        child: Tooltip(
          message: widget.label,
          child: GestureDetector(
            onTap: widget.onPressed,
            behavior: HitTestBehavior.opaque,
            child: AnimatedContainer(
              duration: adaptiveDuration(context, const Duration(milliseconds: 120)),
              constraints: const BoxConstraints(minWidth: 24, minHeight: 24),
              padding: const EdgeInsets.all(4),
              decoration: BoxDecoration(
                color: _hovered ? scheme.surfaceContainerHighest : Colors.transparent,
                borderRadius: BorderRadius.circular(6),
                border: _focused
                    ? Border.all(color: scheme.primary, width: 1.5)
                    : (highContrast
                          ? Border.all(color: scheme.outline)
                          : null),
              ),
              child: Icon(widget.icon, size: 16, color: scheme.onSurface),
            ),
          ),
        ),
      ),
    );
  }
}

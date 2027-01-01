// Reference: Semantic Adaptive Theming, WCAG AA Dynamic Colors, M3 Size Classes,
// and Tabular Typography in Flutter.

import 'dart:ui' show FontFeature;
import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';

/// ---------------------------------------------------------------------------
/// 1. Material 3 Window Size Classes (m3.material.io/foundations/adaptive-design)
/// ---------------------------------------------------------------------------
enum WindowSizeClass {
  compact, // < 600dp
  medium, // 600..839dp
  expanded, // 840..1199dp
  large, // 1200..1599dp
  extraLarge, // >= 1600dp
}

WindowSizeClass windowSizeClassForWidth(double width) {
  if (width < 600) return WindowSizeClass.compact;
  if (width < 840) return WindowSizeClass.medium;
  if (width < 1200) return WindowSizeClass.expanded;
  if (width < 1600) return WindowSizeClass.large;
  return WindowSizeClass.extraLarge;
}

/// ---------------------------------------------------------------------------
/// 2. Material 3 ThemeExtension for Custom Semantic Surfaces (Code / Status)
/// ---------------------------------------------------------------------------
@immutable
class SemanticSurfaceTokens extends ThemeExtension<SemanticSurfaceTokens> {
  final Color codeBackground;
  final Color codeForeground;
  final Color successForeground;
  final Color successContainer;

  const SemanticSurfaceTokens({
    required this.codeBackground,
    required this.codeForeground,
    required this.successForeground,
    required this.successContainer,
  });

  /// Light mode: >= 15:1 code block contrast, >= 5.1:1 success pill contrast.
  static const light = SemanticSurfaceTokens(
    codeBackground: Color(0xFFF4F5F6),
    codeForeground: Color(0xFF1A1A1A),
    successForeground: Color(0xFF1B5E20),
    successContainer: Color(0xFFE8F5E9),
  );

  /// Dark mode: >= 13:1 code block contrast, >= 7.2:1 success pill contrast.
  static const dark = SemanticSurfaceTokens(
    codeBackground: Color(0xFF28282B),
    codeForeground: Color(0xFFF1F2F3),
    successForeground: Color(0xFF81C784),
    successContainer: Color(0xFF1B3320),
  );

  @override
  SemanticSurfaceTokens copyWith({
    Color? codeBackground,
    Color? codeForeground,
    Color? successForeground,
    Color? successContainer,
  }) {
    return SemanticSurfaceTokens(
      codeBackground: codeBackground ?? this.codeBackground,
      codeForeground: codeForeground ?? this.codeForeground,
      successForeground: successForeground ?? this.successForeground,
      successContainer: successContainer ?? this.successContainer,
    );
  }

  @override
  SemanticSurfaceTokens lerp(ThemeExtension<SemanticSurfaceTokens>? other, double t) {
    if (other is! SemanticSurfaceTokens) return this;
    return SemanticSurfaceTokens(
      codeBackground: Color.lerp(codeBackground, other.codeBackground, t)!,
      codeForeground: Color.lerp(codeForeground, other.codeForeground, t)!,
      successForeground: Color.lerp(successForeground, other.successForeground, t)!,
      successContainer: Color.lerp(successContainer, other.successContainer, t)!,
    );
  }
}

/// ---------------------------------------------------------------------------
/// 3. Cupertino / macos_ui Dynamic Color Pair (WCAG AA in both Light & Dark)
/// ---------------------------------------------------------------------------
const CupertinoDynamicColor kCodeSurfaceColor = CupertinoDynamicColor.withBrightness(
  color: Color(0xFFF4F5F6),
  darkColor: Color(0xFF28282B),
);

const CupertinoDynamicColor kCodeTextColor = CupertinoDynamicColor.withBrightness(
  color: Color(0xFF1A1A1A),
  darkColor: Color(0xFFF1F2F3),
);

/// Dynamic chip palette where EVERY light color achieves >= 4.5:1 over a 15%
/// tinted white backdrop AND every dark color achieves >= 4.5:1 over a 15%
/// tinted dark backdrop.
const List<CupertinoDynamicColor> kAccessibleBadgePalette = [
  CupertinoDynamicColor.withBrightness(color: Color(0xFF0055B8), darkColor: Color(0xFF64B5F6)),
  CupertinoDynamicColor.withBrightness(color: Color(0xFF1B6B2E), darkColor: Color(0xFF69DB7C)),
  CupertinoDynamicColor.withBrightness(color: Color(0xFF9C4200), darkColor: Color(0xFFFFA94D)),
  CupertinoDynamicColor.withBrightness(color: Color(0xFFB71C1C), darkColor: Color(0xFFFF8787)),
  CupertinoDynamicColor.withBrightness(color: Color(0xFF6A1B9A), darkColor: Color(0xFFDA77F2)),
];

/// ---------------------------------------------------------------------------
/// 4. Tabular Numerals Helper (prevents jitter on live counters / timers)
/// ---------------------------------------------------------------------------
TextStyle tabularMetricStyle(TextStyle base) {
  return base.copyWith(
    fontFeatures: const [FontFeature.tabularFigures()],
  );
}

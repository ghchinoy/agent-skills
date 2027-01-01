#!/usr/bin/env python3
"""Zero-dependency offline WCAG 2.1, Material 3 & Apple HIG color contrast calculator.

Computes exact sRGB relative-luminance contrast ratios (including alpha-over-backdrop
compositing) against WCAG 2.1 AA/AAA, Material 3, and Apple HIG thresholds:
  - Regular text (< 18 pt): >= 4.5:1 (WCAG AA / HIG minimum)
  - Large text (>= 18 pt) or Bold >= 14 pt: >= 3.0:1 (WCAG AA Large / HIG)
  - Enhanced target (AAA / Dark Mode preferred): >= 7.0:1

Accepts:
  - Flutter Dart literals: Color(0xAARRGGBB), 0xAARRGGBB, 0xRRGGBB
  - CSS/Web hex: #RGB, #RRGGBB, #RRGGBBAA
  - CSS functional: rgb(r,g,b), rgba(r,g,b,a) (0..255 or 0..1 floats)
  - Presets: white, black, apple-* / apple-*-dark, material-surface-light, material-surface-dark
"""

from __future__ import annotations

import argparse
import json
import re
from typing import Any

PRESET_COLORS: dict[str, str] = {
    "white": "#FFFFFF",
    "black": "#000000",
    "material-surface-light": "#FEF7FF",
    "material-surface-dark": "#141218",
    "macos-window-light": "#ECECEC",
    "macos-window-dark": "#1E1E1E",
    "apple-red": "#FF3B30",
    "apple-red-dark": "#FF453A",
    "apple-orange": "#FF9500",
    "apple-orange-dark": "#FF9F0A",
    "apple-yellow": "#FFCC00",
    "apple-yellow-dark": "#FFD60A",
    "apple-green": "#34C759",
    "apple-green-dark": "#30D158",
    "apple-mint": "#00C7BE",
    "apple-mint-dark": "#63E6E2",
    "apple-teal": "#30B0C7",
    "apple-teal-dark": "#40C8E0",
    "apple-cyan": "#32ADE6",
    "apple-cyan-dark": "#64D2FF",
    "apple-blue": "#007AFF",
    "apple-blue-dark": "#0A84FF",
    "apple-indigo": "#5856D6",
    "apple-indigo-dark": "#5E5CE6",
    "apple-purple": "#AF52DE",
    "apple-purple-dark": "#BF5AF2",
    "apple-pink": "#FF2D55",
    "apple-pink-dark": "#FF375F",
    "apple-gray": "#8E8E93",
    "apple-gray-dark": "#98989D",
}


def parse_color(raw: str) -> tuple[float, float, float, float]:
    s = raw.strip()
    preset = PRESET_COLORS.get(s.lower())
    if preset is not None:
        s = preset

    # Flutter Color(0xAARRGGBB) wrapper
    m_dart = re.match(r"^(?:const\s+)?Color\(\s*(0x[0-9a-fA-F]{6,8})\s*\)$", s)
    if m_dart:
        s = m_dart.group(1)

    # Dart 0xAARRGGBB or 0xRRGGBB hex literal
    if s.lower().startswith("0x"):
        hx = s[2:]
        if len(hx) == 8:
            a = int(hx[0:2], 16) / 255.0
            r = int(hx[2:4], 16) / 255.0
            g = int(hx[4:6], 16) / 255.0
            b = int(hx[6:8], 16) / 255.0
            return (r, g, b, a)
        if len(hx) == 6:
            r = int(hx[0:2], 16) / 255.0
            g = int(hx[2:4], 16) / 255.0
            b = int(hx[4:6], 16) / 255.0
            return (r, g, b, 1.0)
        raise ValueError(f"Unsupported Dart hex color: {raw}")

    if s.startswith("#"):
        hx = s[1:]
        if len(hx) == 3:
            r, g, b = (int(c * 2, 16) / 255.0 for c in hx)
            return (r, g, b, 1.0)
        if len(hx) == 6:
            r = int(hx[0:2], 16) / 255.0
            g = int(hx[2:4], 16) / 255.0
            b = int(hx[4:6], 16) / 255.0
            return (r, g, b, 1.0)
        if len(hx) == 8:
            r = int(hx[0:2], 16) / 255.0
            g = int(hx[2:4], 16) / 255.0
            b = int(hx[4:6], 16) / 255.0
            a = int(hx[6:8], 16) / 255.0
            return (r, g, b, a)
        raise ValueError(f"Unsupported hex color: {raw}")

    m = re.match(
        r"^rgba?\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)(?:\s*,\s*([0-9.]+))?\s*\)$",
        s,
        re.IGNORECASE,
    )
    if m:
        r, g, b = float(m.group(1)), float(m.group(2)), float(m.group(3))
        a = float(m.group(4)) if m.group(4) is not None else 1.0
        if max(r, g, b) > 1.0:
            r, g, b = r / 255.0, g / 255.0, b / 255.0
        return (
            min(max(r, 0.0), 1.0),
            min(max(g, 0.0), 1.0),
            min(max(b, 0.0), 1.0),
            min(max(a, 0.0), 1.0),
        )

    raise ValueError(
        f"Unsupported color format: {raw} "
        "(use 0xAARRGGBB, Color(0xAARRGGBB), #RRGGBB, #RRGGBBAA, rgb(...), rgba(...), or preset)"
    )


def composite_over(
    fg: tuple[float, float, float, float], bg: tuple[float, float, float, float]
) -> tuple[float, float, float]:
    fr, fg_c, fb, fa = fg
    br, bg_c, bb, _ = bg
    return (
        fr * fa + br * (1.0 - fa),
        fg_c * fa + bg_c * (1.0 - fa),
        fb * fa + bb * (1.0 - fa),
    )


def _linearize(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple[float, float, float]) -> float:
    r, g, b = rgb
    return 0.2126 * _linearize(r) + 0.7152 * _linearize(g) + 0.0722 * _linearize(b)


def contrast_ratio(c1: tuple[float, float, float], c2: tuple[float, float, float]) -> float:
    l1 = relative_luminance(c1)
    l2 = relative_luminance(c2)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        round(rgb[0] * 255),
        round(rgb[1] * 255),
        round(rgb[2] * 255),
    )


def evaluate_contrast(
    foreground: str,
    background: str,
    backdrop: str | None = None,
    font_size_pt: float = 13.0,
    bold: bool = False,
) -> dict[str, Any]:
    fg = parse_color(foreground)
    bg = parse_color(background)

    if bg[3] < 1.0:
        if backdrop is None:
            return {
                "foreground": foreground,
                "background": background,
                "compliance": "unknown",
                "reason": "Translucent background requires an opaque --backdrop color for exact contrast calculation.",
            }
        bd = parse_color(backdrop)
        if bd[3] < 1.0:
            raise ValueError("Backdrop color must be opaque (alpha == 1.0).")
        eff_bg = composite_over(bg, bd)
    else:
        eff_bg = (bg[0], bg[1], bg[2])

    eff_fg = composite_over(fg, (*eff_bg, 1.0)) if fg[3] < 1.0 else (fg[0], fg[1], fg[2])
    ratio = contrast_ratio(eff_fg, eff_bg)

    is_large_wcag = font_size_pt >= 18.0 or (bold and font_size_pt >= 14.0)
    required = 3.0 if is_large_wcag else 4.5
    category = "large" if is_large_wcag else "regular"

    return {
        "foreground": foreground,
        "background": background,
        "effective_foreground": rgb_to_hex(eff_fg),
        "effective_background": rgb_to_hex(eff_bg),
        "font_size_pt": font_size_pt,
        "bold": bold,
        "compliance": "known",
        "ratio": round(ratio, 2),
        "ratio_exact": round(ratio, 6),
        "wcag": {
            "category": category,
            "required_ratio": required,
            "pass": ratio >= required,
            "aa_normal": ratio >= 4.5,
            "aa_large": ratio >= 3.0,
            "aaa_normal": ratio >= 7.0,
            "aaa_large": ratio >= 4.5,
        },
        "hig": {
            "all_appearances_min_4_5": ratio >= 4.5,
            "preferred_target_7_0": ratio >= 7.0,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Offline WCAG 2.1, Material 3 & Apple HIG color contrast calculator (supports Flutter 0xAARRGGBB)"
    )
    parser.add_argument(
        "--fg",
        required=True,
        help="Foreground color (0xAARRGGBB, Color(0xAARRGGBB), #RRGGBB, rgba(), or preset)",
    )
    parser.add_argument(
        "--bg",
        required=True,
        help="Background color (0xAARRGGBB, Color(0xAARRGGBB), #RRGGBB, rgba(), or preset)",
    )
    parser.add_argument("--backdrop", help="Opaque backdrop color when --bg is translucent")
    parser.add_argument("--size", type=float, default=13.0, help="Font size in pt/dp (default: 13.0)")
    parser.add_argument("--bold", action="store_true", help="Whether text uses bold weight")
    parser.add_argument("--fail-below", type=float, help="Exit non-zero if computed ratio is below threshold")
    args = parser.parse_args(argv)

    result = evaluate_contrast(args.fg, args.bg, args.backdrop, args.size, args.bold)
    print(json.dumps(result, indent=2))

    if args.fail_below is not None and result.get("compliance") == "known":
        if result["ratio_exact"] < args.fail_below:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

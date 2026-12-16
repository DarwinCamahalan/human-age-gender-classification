"""Colour maths used by the theme: WCAG contrast ratios and a helper that nudges a
hue until it is readable on a given background.

The chart and chip colours come from the original app and are kept exactly as they
are for fills. Where the same hue has to carry text, or has to act as the visible
boundary of a shape, `readable` returns the nearest lighter or darker shade of the
same hue that reaches the required ratio.
"""
from __future__ import annotations

import colorsys
from functools import lru_cache

Rgb = tuple[float, float, float]


def to_rgb(color: str) -> Rgb:
    value = color.lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def to_hex(rgb: Rgb) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(c * 255))) for c in rgb)


def luminance(color: str) -> float:
    """WCAG 2.1 relative luminance."""
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(foreground: str, background: str) -> float:
    """WCAG 2.1 contrast ratio, 1.0 to 21.0."""
    a, b = luminance(foreground), luminance(background)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def blend(foreground: str, background: str, alpha: float) -> str:
    """Flatten a translucent fill onto its background."""
    f, b = to_rgb(foreground), to_rgb(background)
    return to_hex(tuple(f[i] * alpha + b[i] * (1 - alpha) for i in range(3)))  # type: ignore[arg-type]


@lru_cache(maxsize=512)
def readable(color: str, background: str, target: float = 4.5) -> str:
    """The same hue, moved away from `background` in lightness until it reaches `target`."""
    if ratio(color, background) >= target:
        return color
    hue, light, saturation = colorsys.rgb_to_hls(*to_rgb(color))
    direction = -1 if luminance(background) > 0.18 else 1
    for step in range(1, 101):
        candidate = to_hex(colorsys.hls_to_rgb(hue, min(1.0, max(0.0, light + direction * step / 100)), saturation))
        if ratio(candidate, background) >= target:
            return candidate
    return "#000000" if direction < 0 else "#ffffff"

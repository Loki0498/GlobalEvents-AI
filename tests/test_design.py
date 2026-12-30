"""Check that text is easy to read in both themes."""

import tomllib
from pathlib import Path

import pytest

CONFIG = Path(__file__).resolve().parent.parent / ".streamlit" / "config.toml"
THEME = tomllib.loads(CONFIG.read_text(encoding="utf-8"))["theme"]


def brightness(colour):
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(one, two):
    light, dark = sorted([brightness(one), brightness(two)], reverse=True)
    return (light + 0.05) / (dark + 0.05)


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_text_contrast_is_at_least_4_5(mode):
    theme = THEME[mode]
    pairs = [("#FFFFFF", theme["primaryColor"])]
    for text in ("textColor", "grayTextColor", "linkColor"):
        pairs += [(theme[text], theme["backgroundColor"]),
                  (theme[text], theme["secondaryBackgroundColor"])]
    pairs += [(theme[f"{c}TextColor"], theme[f"{c}BackgroundColor"])
              for c in ("green", "orange", "red")]
    for text, background in pairs:
        assert contrast(text, background) >= 4.5, (mode, text, background)

import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
REQUIRED = {
    "bg1",
    "bg2",
    "panel",
    "track",
    "accent",
    "accent2",
    "text",
    "muted",
    "success",
    "error",
}


def load_themes():
    tree = ast.parse((ROOT / "control_pantalla.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "THEMES" for t in node.targets
        ):
            return ast.literal_eval(node.value)
    raise AssertionError("THEMES not found")


def luminance(hex_color):
    h = hex_color.lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


class ThemesTests(unittest.TestCase):
    def setUp(self):
        self.themes = load_themes()

    def test_expected_number_of_themes(self):
        self.assertEqual(len(self.themes), 12)

    def test_shape(self):
        for key, theme in self.themes.items():
            with self.subTest(theme=key):
                self.assertIsInstance(key, str)
                self.assertIn("name", theme)
                self.assertIn("name_en", theme)
                self.assertEqual(
                    set(theme), REQUIRED | {"name", "name_en"}
                )
                for color in REQUIRED | {"name", "name_en"}:
                    if color in REQUIRED:
                        self.assertRegex(theme[color], COLOR_RE)

    def test_text_contrast(self):
        for key, theme in self.themes.items():
            with self.subTest(theme=key):
                self.assertGreaterEqual(
                    contrast(theme["text"], theme["bg1"]), 4.5
                )
                self.assertGreaterEqual(
                    contrast(theme["text"], theme["panel"]), 4.5
                )

    def test_accent_on_background(self):
        for key, theme in self.themes.items():
            with self.subTest(theme=key):
                # El acento se usa para títulos, sliders y líneas: debe leerse.
                self.assertGreaterEqual(
                    contrast(theme["accent"], theme["bg1"]), 2.0
                )


if __name__ == "__main__":
    unittest.main()

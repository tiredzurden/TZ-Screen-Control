import ast
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _module_src(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
        return fh.read()


def _dict_assign(tree, name):
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == name:
                    return ast.literal_eval(node.value)
    raise AssertionError(f"{name} not found")


class StylesTests(unittest.TestCase):
    def setUp(self):
        src = _module_src("control_pantalla.py")
        self.styles = _dict_assign(ast.parse(src), "STYLES")
        self.src = src

    def test_expected_styles(self):
        self.assertEqual(
            set(self.styles),
            {
                "neon",
                "orbitron",
                "rajdhani",
                "terminal",
                "compact",
                "classic",
                "wide",
                "big_mono",
                "minimal",
            },
        )

    def test_entries_have_names_and_fonts(self):
        for key, style in self.styles.items():
            with self.subTest(style=key):
                self.assertTrue(style["name"])
                self.assertTrue(style["name_en"])
                self.assertTrue(style["family"])
                self.assertTrue(style["title_family"])

    def test_sizes_are_sane(self):
        for key, style in self.styles.items():
            with self.subTest(style=key):
                self.assertGreaterEqual(style["size"], 10)
                self.assertGreaterEqual(style["title_size"], 12)
                self.assertGreaterEqual(style["value_size"], 9)
                self.assertGreaterEqual(style["title_spacing"], 0)
                self.assertGreaterEqual(style["micro_spacing"], 0)

    def test_default_style_exists(self):
        self.assertIn("neon", self.styles)

    def test_qss_template_uses_style_values(self):
        tree = ast.parse(self.src)
        fn = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "build_qss"
        )
        src = ast.get_source_segment(self.src, fn)
        for key in ("family", "title_family", "title_size", "title_spacing", "micro_spacing", "value_size"):
            self.assertIn("{" + key + "}", src)


if __name__ == "__main__":
    unittest.main()

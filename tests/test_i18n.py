import unittest

import i18n


class I18nTests(unittest.TestCase):
    def test_language_parity(self):
        es = set(i18n.STRINGS["es"])
        for code in i18n.LANGUAGES:
            with self.subTest(lang=code):
                self.assertEqual(es, set(i18n.STRINGS[code]))

    def test_no_empty_strings(self):
        for code, table in i18n.STRINGS.items():
            for key, text in table.items():
                with self.subTest(lang=code, key=key):
                    self.assertTrue(text.strip())

    def test_formatting(self):
        self.assertEqual(
            i18n.translate("en", "status.profile_saved", name="Escritorio"),
            "Profile 'Escritorio' saved",
        )
        self.assertEqual(
            i18n.translate("es", "status.profile_saved", name="Escritorio"),
            "Perfil 'Escritorio' guardado",
        )
        self.assertEqual(
            i18n.translate("en", "status.scan_found", count=3),
            "Monitors detected: 3",
        )
        self.assertEqual(
            i18n.translate("es", "unsupported.vcp", code=0x14),
            "No soportado por este monitor (VCP 0x14)",
        )

    def test_missing_key_falls_back_to_es(self):
        self.assertEqual(i18n.translate("en", "no.existe.key"), "no.existe.key")

    def test_missing_placeholder_keeps_template(self):
        # Sin el valor por defecto no se rompe: se devuelve la plantilla.
        self.assertEqual(
            i18n.translate("en", "status.sharp"), "Sharpen {value} %"
        )

    def test_set_language(self):
        old = i18n.language()
        i18n.set_language("en")
        self.assertEqual(i18n.language(), "en")
        self.assertEqual(i18n.t("footer.refresh"), "SYNCHRONIZE")
        i18n.set_language(old)
        self.assertEqual(i18n.language(), old)

    def test_unknown_language_falls_back(self):
        i18n.set_language("xx")
        self.assertEqual(i18n.language(), "es")
        i18n.set_language("es")


if __name__ == "__main__":
    unittest.main()

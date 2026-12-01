import unittest

from backend.formatting import normalize_answer, to_speech_text


MESSY_ANSWER = """### Costos de inscripción
¡Claro! Aquí tienes la información:

* **Examen de admisión:** $750.00 MXN
*   Constancia de estudios: *$80*
**Importante: paga antes de la fecha límite.
1) Entra a siisu.upvictoria.edu.mx

| Trámite | Costo |
|---|---|
| Kárdex | $180 |
¿Necesitas algo más? 😊"""


class NormalizeAnswerTests(unittest.TestCase):
    def setUp(self):
        self.answer = normalize_answer(MESSY_ANSWER)

    def test_star_bullets_become_dash_bullets(self):
        self.assertIn("- **Examen de admisión:** $750.00 MXN", self.answer)
        self.assertIn("- Constancia de estudios: $80", self.answer)

    def test_no_stray_asterisks_remain(self):
        without_bold = self.answer.replace("**", "")
        self.assertNotIn("*", without_bold)
        self.assertIn("Importante: paga antes de la fecha límite.", self.answer)

    def test_headings_become_bold_lines(self):
        self.assertTrue(self.answer.startswith("**Costos de inscripción**"))
        self.assertNotIn("#", self.answer)

    def test_numbered_lists_are_normalized(self):
        self.assertIn("1. Entra a siisu.upvictoria.edu.mx", self.answer)

    def test_decimal_amounts_are_untouched(self):
        self.assertIn("$750.00", self.answer)


class SpeechTextTests(unittest.TestCase):
    def setUp(self):
        self.speech = to_speech_text(MESSY_ANSWER)

    def test_speech_has_no_markdown_symbols(self):
        for symbol in ("*", "#", "|", "`", "😊"):
            self.assertNotIn(symbol, self.speech)

    def test_domains_and_amounts_are_read_naturally(self):
        self.assertIn("siisu punto upvictoria punto edu punto mx", self.speech)
        self.assertIn("750 pesos", self.speech)
        self.assertEqual(to_speech_text("Cuesta $2,600.50 MXN"), "Cuesta 2600 pesos con 50 centavos.")

    def test_tables_skip_header_and_read_rows(self):
        self.assertIn("Kárdex: 180 pesos.", self.speech)
        self.assertNotIn("Trámite", self.speech)

    def test_bullets_end_with_a_pause(self):
        self.assertIn("Examen de admisión: 750 pesos.", self.speech)

    def test_emails_are_spoken(self):
        self.assertEqual(
            to_speech_text("Escribe a idiomas@upv.edu.mx"),
            "Escribe a idiomas arroba upv punto edu punto mx.",
        )


if __name__ == "__main__":
    unittest.main()

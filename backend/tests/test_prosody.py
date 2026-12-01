import re
import unittest

from backend.prosody import MAX_SEGMENTS, classify, plan_speech, prosody_for, split_sentences


class ProsodyTests(unittest.TestCase):
    def test_sentence_split_keeps_abbreviations_together(self):
        sentences = split_sentences("Habla con la Dra. Pérez. Está en Av. Nuevas Tecnologías.")
        self.assertEqual(
            sentences,
            ["Habla con la Dra. Pérez.", "Está en Av. Nuevas Tecnologías."],
        )

    def test_tones_are_detected(self):
        self.assertEqual(classify("¿Necesitas algo más?"), "pregunta")
        self.assertEqual(classify("¡Claro que sí!"), "entusiasmo")
        self.assertEqual(classify("Lo siento, no encontré ese dato."), "empatia")
        self.assertEqual(classify("Recuerda pagar antes del viernes."), "enfasis")
        self.assertEqual(classify("La inscripción cuesta $1,800.00."), "dato")
        self.assertEqual(classify("El campus está en Ciudad Victoria."), "neutral")

    def test_prosody_adds_tone_to_the_voice_base_and_matches_edge_format(self):
        rate, pitch, volume = prosody_for("pregunta", base_rate="+4%", base_pitch="+10Hz")
        self.assertEqual((rate, pitch, volume), ("+2%", "+18Hz", "+0%"))
        self.assertRegex(rate, r"^[+-]\d+%$")
        self.assertRegex(pitch, r"^[+-]\d+Hz$")

    def test_prosody_is_clamped(self):
        rate, pitch, _volume = prosody_for("entusiasmo", base_rate="+40%", base_pitch="+40Hz")
        self.assertEqual((rate, pitch), ("+30%", "+30Hz"))

    def test_consecutive_sentences_with_same_tone_are_grouped(self):
        segments = plan_speech("Hola. ¿Cómo estás? ¿Qué necesitas?")
        self.assertEqual([segment.tone for segment in segments], ["entusiasmo", "pregunta"])
        self.assertEqual(segments[1].gesture, "tilt")

    def test_non_expressive_mode_returns_one_neutral_segment(self):
        segments = plan_speech("¡Hola! ¿Cómo estás?", expressive=False)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].tone, "neutral")

    def test_segment_count_is_limited(self):
        text = " ".join("¿Pregunta?" if index % 2 else "Dato normal." for index in range(30))
        self.assertLessEqual(len(plan_speech(text)), MAX_SEGMENTS)
        self.assertTrue(all(re.search(r"\w", segment.text) for segment in plan_speech(text)))


if __name__ == "__main__":
    unittest.main()

import unittest
from pathlib import Path

from backend.rag import Document, KnowledgeIndex, has_relevant_context, load_documents


ROOT = Path(__file__).resolve().parents[2]


class KnowledgeIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = KnowledgeIndex(load_documents(ROOT / "base-conocimiento"))

    def test_loads_markdown_and_structured_json(self):
        sources = {document.document.source for document in self.index.documents}
        self.assertIn("institucional/identidad-y-calidad.md", sources)
        self.assertIn("estructurados/profesores.json", sources)

    def test_retrieves_structured_professor_record(self):
        results = self.index.search("correo de Héctor Hugo Avilés Arriaga", limit=3)
        self.assertTrue(results)
        self.assertIn("Héctor Hugo Avilés Arriaga", results[0][0].text)

    def test_retrieves_campus_information_without_accent_match(self):
        results = self.index.search("direccion del campus de Ciudad Victoria", limit=3)
        self.assertTrue(results)
        self.assertTrue(any("TECNOTAM" in document.text for document, _score in results))

    def test_empty_or_unrelated_query_has_no_matches(self):
        self.assertEqual(self.index.search(""), [])
        self.assertEqual(self.index.search("zzqxv unrelatedtoken"), [])

    def test_context_must_match_multiple_terms_when_query_has_multiple_terms(self):
        query = "capital de Japon"
        matches = self.index.search(query)

        self.assertFalse(has_relevant_context(query, matches))

    def test_context_must_cover_a_meaningful_share_of_a_long_query(self):
        query = "becas calendario admision campus idiomas movilidad biblioteca robótica"
        matches = [
            (
                Document(
                    "servicios/becas.md",
                    "Becas",
                    "Becas, calendario de admisión y requisitos para trámites.",
                ),
                1.0,
            )
        ]

        self.assertFalse(has_relevant_context(query, matches))


if __name__ == "__main__":
    unittest.main()

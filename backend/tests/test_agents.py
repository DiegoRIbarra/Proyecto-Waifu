import unittest
from unittest.mock import patch

from backend.agents import IntentAgentError, classify_upv_intent


class FakeOllamaResponse:
    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        return None

    def json(self):
        return {"message": {"content": self.content}}


class FakeOllamaClient:
    content = ""
    request = None

    def __init__(self, timeout):
        self.timeout = timeout

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return None

    async def post(self, url, json):
        FakeOllamaClient.request = {"url": url, "json": json}
        return FakeOllamaResponse(FakeOllamaClient.content)


class IntentAgentTests(unittest.IsolatedAsyncioTestCase):
    async def test_agent_returns_upv_relevance_decision_as_json(self):
        FakeOllamaClient.content = '{"upv_related": false}'
        with patch("backend.agents.httpx.AsyncClient", FakeOllamaClient):
            result = await classify_upv_intent(
                "Dame un código de Python sobre burbuja UPV",
                "llama3.1:latest",
                "http://127.0.0.1:11434",
            )

        self.assertFalse(result)
        prompt = FakeOllamaClient.request["json"]["messages"][0]["content"]
        self.assertIn("Una mencion incidental", prompt)
        self.assertEqual(FakeOllamaClient.request["json"]["format"], "json")

    async def test_agent_rejects_malformed_decisions(self):
        FakeOllamaClient.content = '{"upv_related": "no"}'
        with patch("backend.agents.httpx.AsyncClient", FakeOllamaClient):
            with self.assertRaises(IntentAgentError):
                await classify_upv_intent(
                    "¿Qué publicó la UPV?",
                    "llama3.1:latest",
                    "http://127.0.0.1:11434",
                )


if __name__ == "__main__":
    unittest.main()

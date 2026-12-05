import unittest
from unittest.mock import patch

import httpx

from backend.web_search import WebSearchError, search_upv_web


class FakeFirecrawlResponse:
    def __init__(self, social=False):
        self.social = social

    def raise_for_status(self):
        return None

    def json(self):
        if self.social:
            return {
                "success": True,
                "data": {
                    "web": [
                        {
                            "title": "Publicación de la UPV",
                            "url": "https://www.facebook.com/upv/event",
                            "description": "Aviso público de la comunidad UPV.",
                        }
                    ]
                },
            }
        return {
            "success": True,
            "data": {
                "web": [
                    {
                        "title": "Aviso UPV",
                        "url": "https://upvictoria.edu.mx/aviso",
                        "markdown": "Contenido completo del aviso.",
                    },
                    {
                        "title": "Duplicado",
                        "url": "https://upvictoria.edu.mx/aviso#seccion",
                        "markdown": "Contenido duplicado.",
                    },
                    {
                        "title": "URL local",
                        "url": "http://127.0.0.1/admin",
                        "markdown": "No debe usarse.",
                    },
                ],
                "news": [
                    {
                        "title": "Noticia UPV",
                        "url": "https://periodico.example/noticia",
                        "snippet": "La noticia menciona a la Universidad Politécnica de Victoria.",
                        "date": "2026-12-01",
                    }
                ],
            },
        }


class FakeFirecrawlClient:
    requests = []

    def __init__(self, timeout):
        self.timeout = timeout

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return None

    async def post(self, url, headers, json, timeout=None):
        FakeFirecrawlClient.requests.append(
            {"url": url, "headers": headers, "json": json, "timeout": timeout}
        )
        return FakeFirecrawlResponse(social="site:facebook.com" in json["query"])


class SocialTimeoutFirecrawlClient(FakeFirecrawlClient):
    async def post(self, url, headers, json, timeout=None):
        if "site:facebook.com" in json["query"]:
            raise httpx.ReadTimeout("social search timed out")
        return await super().post(url, headers, json, timeout=timeout)


class PrimaryTimeoutFirecrawlClient(FakeFirecrawlClient):
    async def post(self, url, headers, json, timeout=None):
        if "site:facebook.com" not in json["query"]:
            raise httpx.ReadTimeout("primary search timed out")
        return await super().post(url, headers, json, timeout=timeout)


class WebSearchTests(unittest.IsolatedAsyncioTestCase):
    async def test_search_combines_sources_and_discards_duplicate_or_local_urls(self):
        FakeFirecrawlClient.requests = []
        with patch("backend.web_search.httpx.AsyncClient", FakeFirecrawlClient), \
             patch("backend.web_search.FIRECRAWL_BASE_URL", "http://127.0.0.1:3002/v2"), \
             patch("backend.web_search.FIRECRAWL_API_KEY", "test-token"):
            results = await search_upv_web("¿Qué publicó la UPV?")

        self.assertEqual(len(results), 3)
        self.assertEqual(
            {result.category for result in results},
            {"web", "news", "social"},
        )
        self.assertEqual(
            next(result for result in results if result.category == "news").published_at,
            "2026-12-01",
        )
        self.assertEqual(
            {request["url"] for request in FakeFirecrawlClient.requests},
            {"http://127.0.0.1:3002/v2/search"},
        )
        self.assertEqual(
            {request["headers"]["Authorization"] for request in FakeFirecrawlClient.requests},
            {"Bearer test-token"},
        )
        self.assertEqual(
            next(
                request["json"]["sources"]
                for request in FakeFirecrawlClient.requests
                if "site:facebook.com" not in request["json"]["query"]
            ),
            [{"type": "web"}, {"type": "news"}],
        )
        self.assertEqual(
            next(
                request["json"]["timeout"]
                for request in FakeFirecrawlClient.requests
                if "site:facebook.com" not in request["json"]["query"]
            ),
            10000,
        )
        self.assertEqual(
            next(
                request["json"]["limit"]
                for request in FakeFirecrawlClient.requests
                if "site:facebook.com" not in request["json"]["query"]
            ),
            3,
        )
        self.assertEqual(
            next(
                request["timeout"]
                for request in FakeFirecrawlClient.requests
                if "site:facebook.com" not in request["json"]["query"]
            ),
            12.0,
        )
        self.assertEqual(
            next(
                request["timeout"]
                for request in FakeFirecrawlClient.requests
                if "site:facebook.com" in request["json"]["query"]
            ),
            5.0,
        )

    async def test_social_timeout_does_not_discard_primary_web_and_news_results(self):
        FakeFirecrawlClient.requests = []
        with patch("backend.web_search.httpx.AsyncClient", SocialTimeoutFirecrawlClient):
            results = await search_upv_web("¿Qué premios recientes recibió la UPV?")

        self.assertTrue(results)
        self.assertEqual(
            {result.category for result in results},
            {"web", "news"},
        )

    async def test_primary_search_timeout_is_reported(self):
        with patch("backend.web_search.httpx.AsyncClient", PrimaryTimeoutFirecrawlClient):
            with self.assertRaisesRegex(WebSearchError, "agotó el tiempo"):
                await search_upv_web("¿Qué premios recientes recibió la UPV?")


if __name__ == "__main__":
    unittest.main()

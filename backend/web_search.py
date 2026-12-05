import asyncio
import ipaddress
import logging
import os
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx


MAX_RESULTS = 8
MAX_CONTENT_CHARS = 2500
FIRECRAWL_BASE_URL = os.environ.get(
    "FIRECRAWL_BASE_URL",
    "http://127.0.0.1:3002/v2",
).rstrip("/")
FIRECRAWL_API_KEY = os.environ.get("FIRECRAWL_API_KEY")
LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class WebResult:
    title: str
    url: str
    content: str
    published_at: str | None = None
    category: str = "web"


class WebSearchError(Exception):
    pass


def _is_public_http_url(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        if parsed.scheme not in {"http", "https"} or not hostname:
            return False
        if parsed.username or parsed.password:
            return False
        if hostname.lower() == "localhost" or hostname.lower().endswith((".localhost", ".local")):
            return False
        try:
            if not ipaddress.ip_address(hostname).is_global:
                return False
        except ValueError:
            pass
        return True
    except ValueError:
        return False


def _as_text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _parse_results(payload: object, social: bool = False) -> list[WebResult]:
    if not isinstance(payload, dict) or payload.get("success") is False:
        raise WebSearchError("Firecrawl devolvió una respuesta inválida.")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise WebSearchError("Firecrawl no devolvió resultados en el formato esperado.")

    results: list[WebResult] = []
    seen_urls: set[str] = set()
    for category in ("web", "news"):
        entries = data.get(category, [])
        if not isinstance(entries, list):
            continue
        category_count = 0
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            url = _as_text(entry.get("url"))
            if not _is_public_http_url(url):
                continue
            normalized_url = urlsplit(url)._replace(fragment="").geturl().rstrip("/")
            if normalized_url in seen_urls:
                continue
            title = _as_text(entry.get("title")) or urlsplit(url).hostname or "Fuente web"
            content = _as_text(entry.get("markdown"))
            if not content:
                content = _as_text(entry.get("description")) or _as_text(entry.get("snippet"))
            if not content:
                continue

            results.append(
                WebResult(
                    title=title[:300],
                    url=url,
                    content=content[:MAX_CONTENT_CHARS],
                    published_at=_as_text(entry.get("date")) or None,
                    category="social" if social else category,
                )
            )
            seen_urls.add(normalized_url)
            category_count += 1
            if category_count >= (2 if social else 3) or len(results) >= MAX_RESULTS:
                break
        if len(results) >= MAX_RESULTS:
            break
    return results


async def search_upv_web(question: str) -> list[WebResult]:
    search_text = " ".join(question.split())[:400]
    query = f'{search_text} "Universidad Politécnica de Victoria"'
    social_query = (
        f'site:facebook.com {search_text} "Universidad Politécnica de Victoria"'
    )
    headers = {"Content-Type": "application/json"}
    if FIRECRAWL_API_KEY:
        headers["Authorization"] = f"Bearer {FIRECRAWL_API_KEY}"

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response, social_response = await asyncio.gather(
                client.post(
                    f"{FIRECRAWL_BASE_URL}/search",
                    headers=headers,
                    json={
                        "query": query,
                        "sources": [{"type": "web"}, {"type": "news"}],
                        "limit": 3,
                        "country": "MX",
                        "location": "Ciudad Victoria,Tamaulipas,Mexico",
                        "safe": True,
                        "timeout": 10000,
                    },
                    timeout=12.0,
                ),
                client.post(
                    f"{FIRECRAWL_BASE_URL}/search",
                    headers=headers,
                    json={
                        "query": social_query,
                        "sources": [{"type": "web"}],
                        "limit": 2,
                        "country": "MX",
                        "location": "Ciudad Victoria,Tamaulipas,Mexico",
                        "safe": True,
                        "timeout": 5000,
                    },
                    timeout=5.0,
                ),
                return_exceptions=True,
            )
    except httpx.TimeoutException as error:
        raise WebSearchError("La búsqueda web agotó el tiempo de espera.") from error
    except httpx.HTTPError as error:
        raise WebSearchError(f"No se pudo consultar Firecrawl: {error}") from error

    if isinstance(response, httpx.TimeoutException):
        raise WebSearchError("La búsqueda web agotó el tiempo de espera.") from response
    if isinstance(response, httpx.HTTPError):
        raise WebSearchError(f"No se pudo consultar Firecrawl: {response}") from response
    if isinstance(response, BaseException):
        raise response

    try:
        response.raise_for_status()
        payload = response.json()
    except httpx.HTTPError as error:
        raise WebSearchError(f"No se pudo consultar Firecrawl: {error}") from error
    except ValueError as error:
        raise WebSearchError("Firecrawl devolvió una respuesta que no es JSON válido.") from error

    results = _parse_results(payload)
    seen_urls = {
        urlsplit(result.url)._replace(fragment="").geturl().rstrip("/")
        for result in results
    }
    if isinstance(social_response, httpx.TimeoutException):
        LOGGER.warning("La búsqueda social de Firecrawl agotó el tiempo de espera.")
    elif isinstance(social_response, httpx.HTTPError):
        LOGGER.warning("Falló la búsqueda social de Firecrawl: %s", social_response)
    elif isinstance(social_response, BaseException):
        raise social_response
    else:
        try:
            social_response.raise_for_status()
            social_payload = social_response.json()
            social_results = _parse_results(social_payload, social=True)
        except httpx.HTTPError as error:
            LOGGER.warning("Falló la búsqueda social de Firecrawl: %s", error)
        except (ValueError, WebSearchError) as error:
            LOGGER.warning("Firecrawl devolvió resultados sociales inválidos: %s", error)
        else:
            for result in social_results:
                normalized_url = urlsplit(result.url)._replace(fragment="").geturl().rstrip("/")
                if normalized_url not in seen_urls and len(results) < MAX_RESULTS:
                    results.append(result)
                    seen_urls.add(normalized_url)

    def priority(result: WebResult) -> tuple[int, int]:
        hostname = (urlsplit(result.url).hostname or "").lower()
        official = hostname == "upvictoria.edu.mx" or hostname.endswith(".upvictoria.edu.mx")
        category_order = {"web": 0, "news": 1, "social": 2}
        return (0 if official else 1, category_order.get(result.category, 3))

    return sorted(results, key=priority)

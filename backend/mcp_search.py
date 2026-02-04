#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP-сервер поиска: только домен istu.ru через Tavily API.
Инструмент: searchSite. Транспорт: stdio.
"""
import json
import logging
import os
import sys

from mcp.server.fastmcp import FastMCP

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] mcp_search: %(message)s",
    stream=sys.stderr,
    force=True,
)
logger = logging.getLogger("mcp_search")

mcp = FastMCP("Search MCP (istu.ru)", json_response=True)

# Максимальная длина content в ответе
CONTENT_MAX_LEN = 500


def _search_tavily(query: str, max_results: int) -> list[dict]:
    """Вызов Tavily API с include_domains=['istu.ru']."""
    try:
        from tavily import TavilyClient
    except ImportError:
        import httpx
        api_key = os.environ.get("TAVILY_API_KEY", "").strip()
        if not api_key:
            return []
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": api_key,
                    "query": query,
                    "include_domains": ["istu.ru"],
                    "max_results": max_results,
                },
                headers={"Content-Type": "application/json"},
            )
            resp.raise_for_status()
            data = resp.json()
        results = data.get("results", [])
        return results

    api_key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not api_key:
        return []
    client = TavilyClient(api_key=api_key)
    response = client.search(query=query, include_domains=["istu.ru"], max_results=max_results)
    return getattr(response, "results", []) or response.get("results", [])


@mcp.tool()
def searchSite(query: str, max_results: int = 3) -> str:
    """
    Поиск только на сайте istu.ru через Tavily API.
    query: поисковый запрос (строка).
    max_results: максимальное число результатов (по умолчанию 3).
    Возвращает список результатов с полями: title, content (до 500 символов), url.
    """
    logger.info("searchSite(query=%r, max_results=%s)", query, max_results)
    api_key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not api_key:
        return json.dumps({"error": "TAVILY_API_KEY не задан. Укажите в .env"}, ensure_ascii=False)

    query = (query or "").strip()
    if not query:
        return json.dumps({"error": "Запрос не может быть пустым", "results": []}, ensure_ascii=False)

    try:
        raw = _search_tavily(query, max_results=max(1, min(20, max_results)))
    except Exception as e:
        logger.exception("Tavily error: %s", e)
        return json.dumps({"error": str(e), "results": []}, ensure_ascii=False)

    results = []
    for r in raw:
        title = (r.get("title") or "").strip()
        url = (r.get("url") or "").strip()
        content = (r.get("content") or "").strip()
        if len(content) > CONTENT_MAX_LEN:
            content = content[:CONTENT_MAX_LEN] + "..."
        results.append({"title": title, "content": content, "url": url})

    return json.dumps({"results": results}, ensure_ascii=False)


if __name__ == "__main__":
    logger.info("Запуск MCP search server (stdio)")
    mcp.run(transport="stdio")

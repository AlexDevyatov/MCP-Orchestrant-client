#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP-сервер суммаризации через DeepSeek API (модель deepseek-chat).
Инструмент: summarize. Транспорт: stdio.
System prompt: «Ты — эксперт по суммаризации. Сократи текст до сути на русском языке.»
"""
import json
import logging
import os
import sys

from mcp.server.fastmcp import FastMCP

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] mcp_summarize: %(message)s",
    stream=sys.stderr,
    force=True,
)
logger = logging.getLogger("mcp_summarize")

mcp = FastMCP("Summarize MCP", json_response=True)

SYSTEM_PROMPT = "Ты — эксперт по суммаризации. Сократи текст до сути на русском языке."


def _call_deepseek(text: str, max_length: int) -> str:
    """Вызов DeepSeek API (deepseek-chat)."""
    try:
        from openai import OpenAI
    except ImportError:
        import httpx
        api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        if not api_key:
            return ""
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                "https://api.deepseek.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": f"Сократи до {max_length} символов по смыслу.\n\n{text[:30000]}"},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()
        choices = data.get("choices", [])
        if not choices:
            return ""
        return (choices[0].get("message") or {}).get("content", "").strip()

    api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        return ""
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Сократи до {max_length} символов по смыслу.\n\n{text[:30000]}"},
        ],
        stream=False,
    )
    content = (resp.choices[0].message.content or "").strip()
    return content


@mcp.tool()
def summarize(text: str, max_length: int = 150) -> str:
    """
    Суммаризация текста через DeepSeek API (модель deepseek-chat).
    text: исходный текст (строка).
    max_length: желаемая максимальная длина выжимки в символах (по умолчанию 150).
    Возвращает: summary (строка).
    """
    logger.info("summarize(len=%s, max_length=%s)", len(text or ""), max_length)
    api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        return json.dumps({"error": "DEEPSEEK_API_KEY не задан. Укажите в .env"}, ensure_ascii=False)

    text = (text or "").strip()
    if not text:
        return json.dumps({"error": "Текст не может быть пустым", "summary": ""}, ensure_ascii=False)

    try:
        summary = _call_deepseek(text, max(50, min(2000, max_length)))
    except Exception as e:
        logger.exception("DeepSeek error: %s", e)
        return json.dumps({"error": str(e), "summary": ""}, ensure_ascii=False)

    if not summary:
        return json.dumps({"error": "Пустой ответ модели", "summary": ""}, ensure_ascii=False)
    return json.dumps({"summary": summary}, ensure_ascii=False)


if __name__ == "__main__":
    logger.info("Запуск MCP summarize server (stdio)")
    mcp.run(transport="stdio")

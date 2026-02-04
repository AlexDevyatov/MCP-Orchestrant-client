#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP-сервер сохранения в ./outputs/ с таймстемпом.
Инструмент: saveToFile. Транспорт: stdio.
Валидация имени файла: блокировка ../ и недопустимых символов, замена на _.
"""
import json
import logging
import os
import re
import sys
from datetime import datetime

from mcp.server.fastmcp import FastMCP

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] mcp_save: %(message)s",
    stream=sys.stderr,
    force=True,
)
logger = logging.getLogger("mcp_save")

# Папка для сохранения (относительно текущей рабочей директории backend)
OUTPUTS_DIR = os.environ.get("OUTPUTS_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs"))

# Недопустимые последовательности и символы в имени файла
FORBIDDEN_PATTERN = re.compile(r"\.\./|\.\.\\\\|/|\\\\|[<>:\"|?*\x00-\x1f]")
# Допустимые в имени файла: буквы, цифры, дефис, подчёркивание, точка
SAFE_CHAR_PATTERN = re.compile(r"^[a-zA-Zа-яА-ЯёЁ0-9_\-.]$")


def safe_filename(name: str) -> str:
    """
    Валидация имени файла: удаляет ../ и заменяет недопустимые символы на _.
    Возвращает безопасное имя (без расширения .txt — его добавим отдельно при необходимости).
    """
    if not name or not isinstance(name, str):
        return ""
    # Запрет path traversal и спецсимволов
    s = FORBIDDEN_PATTERN.sub("_", name)
    s = "".join(c if SAFE_CHAR_PATTERN.match(c) else "_" for c in s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:200] if s else ""


mcp = FastMCP("Save MCP", json_response=True)


@mcp.tool()
def saveToFile(content: str, filename: str = "result") -> str:
    """
    Сохранить текст в ./outputs/ с таймстемпом: {filename}_{YYYYMMDD_HHMMSS}.txt.
    content: текст для сохранения (строка).
    filename: базовое имя файла (опционально); проходит валидацию (без ../ и спецсимволов).
    Возвращает: filepath, size_bytes, success.
    """
    logger.info("saveToFile(filename=%r, content_len=%s)", filename, len(content or ""))
    content = (content or "").strip()
    if not content:
        return json.dumps({
            "filepath": "",
            "size_bytes": 0,
            "success": False,
            "error": "Содержимое не может быть пустым",
        }, ensure_ascii=False)

    base = safe_filename((filename or "").strip() or "result")
    if not base:
        base = "result"
    if base.endswith(".txt"):
        base = base[:-4]
    base = base + "_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".txt"

    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUTS_DIR, base)

    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        size_bytes = len(content.encode("utf-8"))
        logger.info("saveToFile: сохранено %s, %s байт", filepath, size_bytes)
        return json.dumps({
            "filepath": filepath,
            "size_bytes": size_bytes,
            "success": True,
        }, ensure_ascii=False)
    except OSError as e:
        logger.exception("saveToFile: %s", e)
        return json.dumps({
            "filepath": "",
            "size_bytes": 0,
            "success": False,
            "error": str(e),
        }, ensure_ascii=False)


if __name__ == "__main__":
    logger.info("Запуск MCP save server (stdio)")
    mcp.run(transport="stdio")

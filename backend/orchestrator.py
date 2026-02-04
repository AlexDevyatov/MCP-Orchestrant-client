#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Оркестратор пайплайна: поиск (istu.ru) → суммаризация (DeepSeek) → сохранение в файл.
FastAPI POST /pipeline, последовательный вызов MCP-инструментов через stdio.
Гарантированное завершение дочерних процессов в finally.
"""
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ModuleNotFoundError:
    # Загрузка .env вручную, если python-dotenv недоступен
    _env_file = Path(__file__).resolve().parent / ".env"
    if _env_file.exists():
        for _line in _env_file.read_text(encoding="utf-8").splitlines():
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _key, _, _val = _line.partition("=")
                os.environ.setdefault(_key.strip(), _val.strip())

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] orchestrator: %(message)s",
    stream=sys.stderr,
    force=True,
)
logger = logging.getLogger("orchestrator")

BACKEND_DIR = Path(__file__).resolve().parent
MCP_TIMEOUT = int(os.environ.get("MCP_TIMEOUT", "90"))

app = FastAPI(title="Pipeline Orchestrator (istu.ru)")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class PipelineRequest(BaseModel):
    query: str
    filename: str | None = None


class PipelineResponse(BaseModel):
    status: str
    summary: str
    saved_to: str
    sources_found: int
    query: str


def _run_mcp_tool(script_name: str, tool_name: str, arguments: dict) -> dict | None:
    """
    Запуск MCP-сервера как подпроцесс (stdio), вызов инструмента, возврат результата.
    Гарантированное завершение процесса (kill при таймауте).
    """
    script = BACKEND_DIR / script_name
    if not script.exists():
        logger.error("Скрипт не найден: %s", script)
        return None

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"

    req_id = 1
    init_req = {
        "jsonrpc": "2.0",
        "id": 0,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "orchestrator", "version": "1.0"},
        },
    }
    init_notif = {"jsonrpc": "2.0", "method": "notifications/initialized"}
    call_req = {
        "jsonrpc": "2.0",
        "id": req_id,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }

    stdin_lines = [
        json.dumps(init_req) + "\n",
        json.dumps(init_notif) + "\n",
        json.dumps(call_req) + "\n",
    ]
    stdin_text = "".join(stdin_lines)

    proc = None
    try:
        proc = subprocess.Popen(
            [sys.executable, str(script)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            cwd=str(BACKEND_DIR),
            env=env,
        )
        try:
            out, err = proc.communicate(input=stdin_text, timeout=MCP_TIMEOUT)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            logger.warning("MCP таймаут: %s", script_name)
            return None
    except Exception as e:
        logger.exception("Ошибка подпроцесса MCP: %s", e)
        return None
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait()

    if proc.returncode != 0 and err:
        logger.warning("MCP stderr: %s", err.strip())

    for line in reversed((out or "").strip().split("\n")):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if obj.get("id") == req_id:
                if "error" in obj:
                    logger.warning("MCP error: %s", obj["error"])
                    return None
                result = obj.get("result")
                if not result:
                    return None
                content = result.get("content", [])
                if not content:
                    return None
                text = content[0].get("text", "")
                if not text:
                    return None
                try:
                    return json.loads(text)
                except json.JSONDecodeError:
                    return {"raw": text}
        except json.JSONDecodeError:
            continue
    return None


@app.post("/pipeline", response_model=PipelineResponse)
async def pipeline(request: PipelineRequest):
    """
    Пайплайн: поиск на istu.ru → суммаризация DeepSeek → сохранение в outputs/.
    """
    query = (request.query or "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="Запрос не может быть пустым")

    logger.info("pipeline: query=%r filename=%r", query, request.filename)

    # 1. Поиск (searchSite)
    search_out = _run_mcp_tool("mcp_search.py", "searchSite", {"query": query, "max_results": 3})
    if not search_out:
        return PipelineResponse(
            status="error",
            summary="",
            saved_to="",
            sources_found=0,
            query=query,
        )
    if "error" in search_out:
        return PipelineResponse(
            status="error",
            summary=search_out.get("error", "Ошибка поиска"),
            saved_to="",
            sources_found=0,
            query=query,
        )

    results = search_out.get("results", [])
    sources_found = len(results)
    combined = "\n\n".join(
        f"## {r.get('title', '')}\n{r.get('url', '')}\n{r.get('content', '')}" for r in results
    ).strip()
    if not combined:
        combined = "По запросу ничего не найдено на istu.ru."

    # 2. Суммаризация (summarize)
    sum_out = _run_mcp_tool("mcp_summarize.py", "summarize", {"text": combined, "max_length": 150})
    if not sum_out:
        return PipelineResponse(
            status="error",
            summary="Ошибка суммаризации",
            saved_to="",
            sources_found=sources_found,
            query=query,
        )
    if "error" in sum_out:
        return PipelineResponse(
            status="error",
            summary=sum_out.get("error", "Ошибка суммаризации"),
            saved_to="",
            sources_found=sources_found,
            query=query,
        )
    summary = sum_out.get("summary", "").strip() or "Суммаризация не получена."

    # 3. Сохранение (saveToFile)
    filename = (request.filename or "").strip() or "result"
    save_out = _run_mcp_tool("mcp_save.py", "saveToFile", {"content": summary, "filename": filename})
    saved_to = ""
    if save_out and save_out.get("success") and "error" not in save_out:
        saved_to = save_out.get("filepath", "")

    return PipelineResponse(
        status="ok" if saved_to else "error",
        summary=summary,
        saved_to=saved_to,
        sources_found=sources_found,
        query=query,
    )


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

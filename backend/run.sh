#!/bin/bash
# Запуск оркестратора через интерпретатор из виртуального окружения
cd "$(dirname "$0")"
exec .venv/bin/python3.12 orchestrator.py

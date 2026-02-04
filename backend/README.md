# Бэкенд: ИжГТУ Ассистент (MCP Pipeline)

Пайплайн: поиск по [istu.ru](https://istu.ru/) → суммаризация (DeepSeek) → сохранение в файл.

## Требования

- **Python 3.10 или новее** (пакет MCP не поддерживает 3.9).

Если у вас установлен только Python 3.9, установите 3.10+:

**macOS (Homebrew):**
```bash
brew install python@3.12
```
Дальше используйте `python3.12` и `pip3.12` (или добавьте в PATH: `export PATH="/opt/homebrew/opt/python@3.12/bin:$PATH"`).

**Проверка версии:**
```bash
python3 --version   # должно быть 3.10+
```

## Пошаговая инструкция для новичка

На современных macOS/Homebrew пакеты нужно ставить **в виртуальное окружение** (venv), а не в систему.

1. Откройте терминал и перейдите в папку бэкенда:
   ```bash
   cd backend
   ```

2. Создайте виртуальное окружение (один раз):
   ```bash
   python3.12 -m venv .venv
   ```
   Если команды `python3.12` нет, используйте `python3` (должен быть 3.10+).

3. Активируйте окружение (в каждом новом терминале перед работой с бэкендом):
   ```bash
   source .venv/bin/activate
   ```
   В начале строки появится `(.venv)` — значит окружение активно.

4. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```

5. Создайте файл с ключами из примера:
   ```bash
   cp .env.example .env
   ```

6. Откройте файл `.env` в редакторе и вставьте свои API-ключи:
   - `TAVILY_API_KEY` — ключ Tavily (поиск по istu.ru). Получить: [tavily.com](https://tavily.com)
   - `DEEPSEEK_API_KEY` — ключ DeepSeek (суммаризация). Получить: [deepseek.com](https://www.deepseek.com)

7. Запустите оркестратор:
   ```bash
   python orchestrator.py
   ```

8. Сервер будет доступен по адресу: **http://localhost:8000**
   - Документация API: http://localhost:8000/docs
   - Проверка здоровья: http://localhost:8000/health
   - Запуск пайплайна: `POST http://localhost:8000/pipeline` с телом `{"query": "расписание ИИТ", "filename": "result"}`

**Повторный запуск:** каждый раз в папке `backend` выполняйте `source .venv/bin/activate`, затем `python orchestrator.py`. Выйти из окружения: `deactivate`.

## Структура

- `mcp_search.py` — MCP-сервер поиска (инструмент **searchSite**, только istu.ru через Tavily).
- `mcp_summarize.py` — MCP-сервер суммаризации (инструмент **summarize**, DeepSeek).
- `mcp_save.py` — MCP-сервер сохранения (инструмент **saveToFile**, папка `./outputs/`, валидация имён файлов).
- `orchestrator.py` — FastAPI-сервер на порту 8000, эндпоинт `POST /pipeline`.

Результаты сохраняются в папку `backend/outputs/` (имя файла с таймстемпом).

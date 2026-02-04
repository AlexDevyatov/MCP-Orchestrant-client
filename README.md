# ИрГТУ Ассистент (MCP Pipeline)

Полноценный пайплайн: **поиск по [istu.ru](https://istu.ru/) → суммаризация (DeepSeek) → сохранение в файл.**

Проект состоит из бэкенда (Python) и Android-клиента (Kotlin) в одном репозитории.

---

## Запуск

### 1. Бэкенд

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Вставьте API-ключи в .env (TAVILY_API_KEY, DEEPSEEK_API_KEY)
python orchestrator.py
```

Сервер будет доступен по адресу **http://localhost:8000**. Подробная инструкция — в [backend/README.md](backend/README.md).

### 2. Android

1. Откройте папку **android/** в Android Studio.
2. Дождитесь синхронизации Gradle.
3. Запустите эмулятор или подключите устройство.
4. Нажмите **▶️ Run**.

Приложение по умолчанию обращается к бэкенду по адресу **http://10.0.2.2:8000** (это localhost хоста при запуске на эмуляторе). Убедитесь, что бэкенд запущен на том же компьютере.

---

## Тестовый запрос

В приложении введите, например:

**расписание занятий ИИТ весна 2026**

и нажмите «Найти и обработать». Результат (суммаризация и путь к сохранённому файлу) отобразится на экране; файл сохранится в `backend/outputs/`.

---

## Структура репозитория

```
├── backend/           # Python: MCP-серверы + FastAPI оркестратор
│   ├── mcp_search.py  # Поиск по istu.ru (Tavily)
│   ├── mcp_summarize.py # Суммаризация (DeepSeek)
│   ├── mcp_save.py    # Сохранение в outputs/
│   ├── orchestrator.py # POST /pipeline
│   ├── requirements.txt
│   └── README.md
├── android/           # Kotlin: приложение ИрГТУ Ассистент
│   ├── app/
│   │   ├── src/main/
│   │   │   ├── java/.../api/   # Retrofit API
│   │   │   ├── java/.../model/
│   │   │   ├── MainActivity.kt
│   │   │   ├── res/
│   │   │   └── AndroidManifest.xml
│   │   └── build.gradle
│   ├── build.gradle
│   └── settings.gradle
└── README.md          # Этот файл
```

---

## Требования

- **Бэкенд:** Python 3.10+, ключи Tavily и DeepSeek.
- **Android:** Android Studio, SDK 24+, для эмулятора — бэкенд на хосте.

Все комментарии и сообщения в проекте — на русском языке, везде используется кодировка UTF-8.

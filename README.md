# Мультимодальный ассистент мониторинга конкурентов

Проект на Python с двумя форматами использования:
- web UI (FastAPI + HTML/JS);
- desktop EXE (`competitionmonitor.exe`, PyQt6).

## Кейс использования

Команда по строительству дачных домов анализирует:
- тексты конкурентов (сильные/слабые стороны, УТП, рекомендации);
- визуальные материалы конкурентов (дизайн и пригодность под нишу);
- контент сайтов конкурентов через парсинг.

Цель кейса: быстро получать структурированную аналитику для улучшения маркетинговой стратегии в нише строительства дачных домов.

Реализовано:
- анализ конкурентного текста (`/analyze_text`);
- анализ изображений (`/analyze_image`);
- демо-парсинг сайта + анализ (`/parse_demo`);
- история последних 10 запросов в `history.json` (`/history`);
- веб-интерфейс на `/`.

## EXE-версия

Готовый desktop-файл:
- `competitionmonitor/dist/competitionmonitor.exe`

Особенности:
- локальный режим desktop-клиента (без HTTP-запросов к localhost);
- прямой вызов модулей анализа;
- сохранение истории в `history.json`.

Сборка EXE из исходников:

```bash
python competitionmonitor/build.py
```

## Требования

- Python 3.10+
- Доступ к GigaChat API (OAuth и chat endpoint)

## Установка

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Настройка `.env`

Минимально:

```env
CLIENT_ID=...
CLIENT_SECRET=...
GIGACHAT_BASIC_AUTH=...   # можно использовать вместо CLIENT_ID/CLIENT_SECRET
GIGACHAT_OAUTH_URL=https://ngw.devices.sberbank.ru:9443/api/v2/oauth
GIGACHAT_CHAT_URL=https://gigachat.devices.sberbank.ru/api/v1/chat/completions
GIGACHAT_SCOPE=GIGACHAT_API_PERS
GIGACHAT_MODEL=GigaChat-2-Max
GIGACHAT_VERIFY=false
```

## Запуск

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Открыть:
- UI: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`

## Структура

- `app/main.py` — API и маршруты;
- `app/gigachat_client.py` — OAuth + запросы к GigaChat;
- `app/parser.py` — извлечение `title/h1/first paragraph`;
- `app/history_store.py` — хранение истории;
- `app/schemas.py` — Pydantic-схемы;
- `static/index.html` — UI.

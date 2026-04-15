# Документация проекта

## Структура проекта

- `app/config.py` — переменные окружения и конфигурация;
- `app/schemas.py` — схемы запросов/ответов;
- `app/gigachat_client.py` — OAuth авторизация и chat-completions для GigaChat;
- `app/parser.py` — извлечение контента из URL;
- `app/history_store.py` — хранение последних 10 операций;
- `app/main.py` — FastAPI-endpoint'ы;
- `static/index.html` — UI для ручного тестирования.

## API

### `POST /analyze_text`

Вход:
```json
{
  "text": "Текст конкурента..."
}
```

Выход:
```json
{
  "success": true,
  "analysis": {
    "strengths": [],
    "weaknesses": [],
    "unique_offers": [],
    "recommendations": [],
    "design_score": 0,
    "animation_potential": 0,
    "summary": ""
  }
}
```

### `POST /analyze_image`

Вход: `multipart/form-data`, поле `file` (изображение).

Выход:
```json
{
  "success": true,
  "analysis": {
    "description": "",
    "marketing_insights": [],
    "visual_style_score": 0,
    "design_score": 0,
    "animation_potential": 0,
    "visual_style_analysis": "",
    "recommendations": []
  }
}
```

### `POST /parse_demo`

Вход:
```json
{
  "url": "https://example.com"
}
```

Выход:
```json
{
  "success": true,
  "parsed_content": {
    "url": "https://example.com",
    "title": "...",
    "h1": "...",
    "first_paragraph": "...",
    "analysis": {
      "strengths": [],
      "weaknesses": [],
      "unique_offers": [],
      "recommendations": [],
      "design_score": 0,
      "animation_potential": 0,
      "summary": ""
    }
  }
}
```

### `GET /history`

Возвращает последние 10 запросов.

## Мультимодальные функции

- Текстовый анализ выполняется через GigaChat с принудительным JSON-форматом.
- Анализ изображения загружает файл в GigaChat Files API и передает `file_id` через `attachments`.
- История хранится локально в `history.json`.

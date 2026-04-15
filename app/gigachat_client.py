import io
import json
import re
import uuid
from datetime import datetime, timedelta
from typing import Any

import httpx
from PIL import Image, UnidentifiedImageError

from app.config import settings
from app.schemas import CompetitorAnalysis, ImageAnalysis


class GigaChatClient:
    MAX_IMAGE_BYTES = 14 * 1024 * 1024

    def __init__(self) -> None:
        self._token: str | None = None
        self._expires_at: datetime | None = None

    async def _get_token(self) -> str:
        if self._token and self._expires_at and datetime.utcnow() < self._expires_at:
            return self._token

        if not settings.basic_auth:
            raise RuntimeError("Не задана авторизация GigaChat в .env")

        headers = {
            "Authorization": f"Basic {settings.basic_auth}",
            "RqUID": str(uuid.uuid4()),
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        }
        data = {"scope": settings.gigachat_scope}

        async with httpx.AsyncClient(verify=settings.ssl_verify, timeout=20.0) as client:
            response = await client.post(settings.gigachat_oauth_url, headers=headers, data=data)

        response.raise_for_status()
        payload = response.json()
        access_token = payload.get("access_token")
        if not access_token:
            raise RuntimeError("OAuth токен GigaChat не получен")

        expires_at_ms = payload.get("expires_at")
        if isinstance(expires_at_ms, int):
            self._expires_at = datetime.utcfromtimestamp(expires_at_ms / 1000) - timedelta(seconds=20)
        else:
            self._expires_at = datetime.utcnow() + timedelta(minutes=25)

        self._token = access_token
        return access_token

    async def _chat(self, messages: list[dict[str, Any]]) -> str:
        token = await self._get_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        payload = {
            "model": settings.gigachat_model,
            "messages": messages,
            "temperature": 0.2,
        }

        async with httpx.AsyncClient(verify=settings.ssl_verify, timeout=60.0) as client:
            response = await client.post(settings.gigachat_chat_url, headers=headers, json=payload)
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 413:
                raise RuntimeError(
                    "GigaChat вернул 413: изображение слишком большое. "
                    "Уменьшите размер файла или качество изображения."
                ) from exc
            if exc.response.status_code == 400:
                detail = self._extract_error_detail(exc.response.text)
                raise RuntimeError(f"GigaChat вернул 400 Bad Request: {detail}") from exc
            if exc.response.status_code == 422:
                detail = self._extract_error_detail(exc.response.text)
                raise RuntimeError(f"GigaChat вернул 422 Unprocessable Entity: {detail}") from exc
            raise
        body = response.json()
        choices = body.get("choices", [])
        if not choices:
            raise RuntimeError("Пустой ответ от GigaChat")
        return choices[0].get("message", {}).get("content", "")

    @staticmethod
    def _extract_json(raw: str) -> dict[str, Any]:
        raw = raw.strip()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
            if not match:
                raise RuntimeError(f"Ответ модели не похож на JSON: {raw[:200]}")
            return json.loads(match.group(0))

    @staticmethod
    def _extract_error_detail(raw: str) -> str:
        if not raw:
            return "пустое тело ошибки"
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                for key in ("message", "error_description", "error", "detail"):
                    if key in parsed and parsed[key]:
                        value = parsed[key]
                        if isinstance(value, str):
                            return value
                        return json.dumps(value, ensure_ascii=False)
            return json.dumps(parsed, ensure_ascii=False)
        except json.JSONDecodeError:
            return raw[:500]

    async def analyze_text(self, text: str) -> CompetitorAnalysis:
        safe_text = text.strip()
        if len(safe_text) > 12000:
            safe_text = safe_text[:12000]

        prompt = (
            "Ты маркетинговый аналитик. Верни СТРОГО JSON со структурой: "
            '{"strengths":[],"weaknesses":[],"unique_offers":[],"recommendations":[],'
            '"design_score":0,"animation_potential":0,"summary":""}. '
            "Наша сфера: строительство дачных домов. "
            "design_score — оценка визуального стиля/презентации (0-10), "
            "animation_potential — пригодность под нашу сферу (0-10). "
            "Анализируй текст конкурента и дай деловые выводы.\n\n"
            f"Текст:\n{safe_text}"
        )
        content = await self._chat(
            [
                {"role": "system", "content": "Отвечай только валидным JSON без markdown."},
                {"role": "user", "content": prompt},
            ]
        )
        data = self._extract_json(content)
        data.setdefault("design_score", 0)
        data.setdefault("animation_potential", 0)
        return CompetitorAnalysis(**data)

    async def analyze_image(self, file_bytes: bytes, filename: str) -> ImageAnalysis:
        prepared_bytes = self._prepare_image_bytes(file_bytes)
        file_id = await self._upload_image(prepared_bytes, filename)

        prompt = (
            "Проанализируй маркетинговое изображение конкурента. "
            "Наша сфера: строительство дачных домов. "
            'Верни только JSON: {"description":"","marketing_insights":[],"visual_style_score":0,'
            '"design_score":0,"animation_potential":0,"visual_style_analysis":"","recommendations":[]}. '
            "Где design_score — оценка визуального стиля (0-10), "
            "animation_potential — пригодность визуала для нашей сферы (0-10)."
        )
        messages = [
            {"role": "system", "content": "Отвечай только JSON."},
            {"role": "user", "content": prompt, "attachments": [file_id]},
        ]
        content = await self._chat(messages)
        data = self._extract_json(content)
        data.setdefault("design_score", 0)
        data.setdefault("animation_potential", 0)
        return ImageAnalysis(**data)

    async def _upload_image(self, file_bytes: bytes, filename: str) -> str:
        token = await self._get_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        files = {
            "file": ("image.jpg", file_bytes, "image/jpeg"),
        }
        data = {"purpose": "general"}
        upload_url = settings.gigachat_chat_url.replace("/chat/completions", "/files")

        async with httpx.AsyncClient(verify=settings.ssl_verify, timeout=60.0) as client:
            response = await client.post(upload_url, headers=headers, data=data, files=files)

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            detail = self._extract_error_detail(exc.response.text)
            raise RuntimeError(f"Ошибка загрузки файла в GigaChat: {detail}") from exc

        payload = response.json()
        file_id = payload.get("id")
        if not file_id:
            raise RuntimeError(f"GigaChat не вернул id файла: {payload}")
        return file_id

    def _prepare_image_bytes(self, file_bytes: bytes) -> bytes:
        """
        Сжимает и уменьшает изображение для загрузки в files API.
        """
        candidates: list[tuple[int, int]] = [
            (1600, 85),
            (1280, 80),
            (1024, 75),
            (800, 70),
            (640, 65),
        ]
        for max_side, quality in candidates:
            prepared = self._resize_and_compress(file_bytes, max_side=max_side, quality=quality)
            if len(prepared) <= self.MAX_IMAGE_BYTES:
                return prepared

        raise RuntimeError(
            "Не удалось подготовить изображение для GigaChat: файл слишком большой даже после сжатия."
        )

    @staticmethod
    def _resize_and_compress(file_bytes: bytes, max_side: int, quality: int) -> bytes:
        try:
            with Image.open(io.BytesIO(file_bytes)) as image:
                if image.mode not in ("RGB", "L"):
                    image = image.convert("RGB")
                elif image.mode == "L":
                    image = image.convert("RGB")

                image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)

                output = io.BytesIO()
                image.save(output, format="JPEG", quality=quality, optimize=True, progressive=True)
                return output.getvalue()
        except UnidentifiedImageError as exc:
            raise RuntimeError("Не удалось прочитать изображение. Поддерживаются стандартные форматы.") from exc


gigachat_client = GigaChatClient()

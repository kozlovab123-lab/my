import json
from pathlib import Path

from app.config import settings
from app.schemas import HistoryItem


class HistoryStore:
    def __init__(self, file_path: str, max_items: int) -> None:
        self.file_path = Path(file_path)
        self.max_items = max_items
        self._ensure_file()

    def _ensure_file(self) -> None:
        if not self.file_path.exists():
            self.file_path.write_text("[]", encoding="utf-8")

    def read(self) -> list[HistoryItem]:
        self._ensure_file()
        raw = self.file_path.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        data = json.loads(raw)
        normalized = [self._normalize_item(item) for item in data]
        if normalized != data:
            self.file_path.write_text(
                json.dumps(normalized, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        data = normalized
        return [HistoryItem(**item) for item in data]

    def add(self, item: HistoryItem) -> None:
        items = self.read()
        items.insert(0, item)
        items = items[: self.max_items]
        payload = [i.model_dump(mode="json") for i in items]
        self.file_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @staticmethod
    def _normalize_item(item: dict) -> dict:
        output_data = item.get("output_data")
        if not isinstance(output_data, dict):
            return item
        item_type = item.get("type")
        if item_type == "image":
            output_data.setdefault("design_score", 0)
            output_data.setdefault("animation_potential", 0)
            return item

        if item_type == "text":
            output_data.setdefault("design_score", 0)
            output_data.setdefault("animation_potential", 0)
            return item

        if item_type == "parse_demo":
            analysis = output_data.get("analysis")
            if isinstance(analysis, dict):
                analysis.setdefault("design_score", 0)
                analysis.setdefault("animation_potential", 0)
        return item


history_store = HistoryStore(
    file_path=settings.history_file,
    max_items=settings.max_history_items,
)

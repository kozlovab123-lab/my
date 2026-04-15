import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

# Resolve project root for local imports in both script/exe modes.
if getattr(sys, "frozen", False):
    base_dir = Path(sys.executable).resolve().parent
else:
    base_dir = Path(__file__).resolve().parent
project_root = base_dir.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from app.gigachat_client import gigachat_client
from app.history_store import history_store
from app.parser import fetch_page_parts
from app.parsingservice import fetch_page_parts_selenium
from app.schemas import HistoryItem


class CompetitionMonitorWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Competition Monitor")
        self.resize(980, 720)

        self.result_area = QPlainTextEdit()
        self.result_area.setReadOnly(True)

        self.image_path: Path | None = None
        self.text_input = QPlainTextEdit()
        self.url_input = QLineEdit("https://lenadom.ru/")
        self.image_label = QLabel("Файл не выбран")

        root = QWidget()
        main_layout = QVBoxLayout(root)

        main_layout.addWidget(QLabel("Локальный режим: без HTTP-запросов к localhost."))

        tabs = QTabWidget()
        tabs.addTab(self._build_text_tab(), "Анализ текста")
        tabs.addTab(self._build_image_tab(), "Анализ изображения")
        tabs.addTab(self._build_parse_tab(), "Parse demo")
        tabs.addTab(self._build_history_tab(), "История")
        main_layout.addWidget(tabs)

        main_layout.addWidget(QLabel("Результат JSON:"))
        main_layout.addWidget(self.result_area, stretch=1)

        self.setCentralWidget(root)

    def _show_json(self, data: dict) -> None:
        self.result_area.setPlainText(json.dumps(data, ensure_ascii=False, indent=2))

    def _build_text_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        self.text_input.setPlaceholderText("Вставьте текст конкурента...")
        btn = QPushButton("Отправить /analyze_text")
        btn.clicked.connect(self.analyze_text)
        layout.addWidget(self.text_input)
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignLeft)
        return tab

    def _build_image_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        choose_btn = QPushButton("Выбрать изображение")
        choose_btn.clicked.connect(self.choose_image)
        send_btn = QPushButton("Отправить /analyze_image")
        send_btn.clicked.connect(self.analyze_image)
        layout.addWidget(choose_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.image_label)
        layout.addWidget(send_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        return tab

    def _build_parse_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        row = QHBoxLayout()
        row.addWidget(QLabel("URL:"))
        row.addWidget(self.url_input)
        layout.addLayout(row)
        btn = QPushButton("Отправить /parse_demo")
        btn.clicked.connect(self.parse_demo)
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignLeft)
        return tab

    def _build_history_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        btn = QPushButton("Загрузить /history")
        btn.clicked.connect(self.load_history)
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignLeft)
        return tab

    def choose_image(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите изображение",
            "",
            "Images (*.png *.jpg *.jpeg *.webp *.bmp *.gif)",
        )
        if file_path:
            self.image_path = Path(file_path)
            self.image_label.setText(str(self.image_path))

    def analyze_text(self) -> None:
        text = self.text_input.toPlainText().strip()
        if len(text) < 10:
            QMessageBox.warning(self, "Ошибка", "Текст должен быть не короче 10 символов")
            return
        try:
            analysis = asyncio.run(gigachat_client.analyze_text(text))
            history_store.add(
                HistoryItem(
                    type="text",
                    input_data={"text": text},
                    output_data=analysis.model_dump(mode="json"),
                    timestamp=datetime.utcnow(),
                )
            )
            self._show_json(
                {
                    "success": True,
                    "timestamp": datetime.utcnow().isoformat(),
                    "error": None,
                    "analysis": analysis.model_dump(mode="json"),
                }
            )
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", str(exc))

    def analyze_image(self) -> None:
        if not self.image_path or not self.image_path.exists():
            QMessageBox.warning(self, "Ошибка", "Сначала выберите файл изображения")
            return
        try:
            content = self.image_path.read_bytes()
            analysis = asyncio.run(gigachat_client.analyze_image(content, self.image_path.name))
            history_store.add(
                HistoryItem(
                    type="image",
                    input_data={"filename": self.image_path.name, "content_type": "application/octet-stream"},
                    output_data=analysis.model_dump(mode="json"),
                    timestamp=datetime.utcnow(),
                )
            )
            self._show_json(
                {
                    "success": True,
                    "timestamp": datetime.utcnow().isoformat(),
                    "error": None,
                    "analysis": analysis.model_dump(mode="json"),
                }
            )
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", str(exc))

    def parse_demo(self) -> None:
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Ошибка", "Введите URL")
            return
        try:
            try:
                parsed = asyncio.run(fetch_page_parts_selenium(url))
            except Exception:
                parsed = asyncio.run(fetch_page_parts(url))

            combined = (
                f"URL: {url}\n"
                f"Title: {parsed.get('title') or '-'}\n"
                f"H1: {parsed.get('h1') or '-'}\n"
                f"First paragraph: {parsed.get('first_paragraph') or '-'}\n"
                f"Top paragraphs: {parsed.get('top_paragraphs') or []}"
            )
            analysis = asyncio.run(gigachat_client.analyze_text(combined))
            parsed_content = {
                "url": url,
                "title": parsed.get("title"),
                "h1": parsed.get("h1"),
                "first_paragraph": parsed.get("first_paragraph"),
                "analysis": analysis.model_dump(mode="json"),
                "error": None,
            }
            history_store.add(
                HistoryItem(
                    type="parse_demo",
                    input_data={"url": url},
                    output_data=parsed_content,
                    timestamp=datetime.utcnow(),
                )
            )
            self._show_json(
                {
                    "success": True,
                    "timestamp": datetime.utcnow().isoformat(),
                    "error": None,
                    "parsed_content": parsed_content,
                }
            )
        except Exception as exc:
            self._show_json(
                {
                    "success": False,
                    "timestamp": datetime.utcnow().isoformat(),
                    "error": str(exc),
                    "parsed_content": {
                        "url": url,
                        "title": None,
                        "h1": None,
                        "first_paragraph": None,
                        "analysis": None,
                        "error": str(exc),
                    },
                }
            )

    def load_history(self) -> None:
        try:
            items = [item.model_dump(mode="json") for item in history_store.read()]
            self._show_json(
                {
                    "success": True,
                    "timestamp": datetime.utcnow().isoformat(),
                    "error": None,
                    "history": items,
                }
            )
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", str(exc))


def main() -> int:
    app = QApplication(sys.argv)
    window = CompetitionMonitorWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

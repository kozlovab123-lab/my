from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.gigachat_client import gigachat_client
from app.history_store import history_store
from app.parser import fetch_page_parts
from app.parsingservice import fetch_page_parts_selenium
from app.schemas import (
    HistoryItem,
    HistoryResponse,
    ParseDemoRequest,
    ParseDemoResponse,
    ParsedContent,
    TextAnalysisRequest,
    TextAnalysisResponse,
    ImageAnalysisResponse,
)

app = FastAPI(title="Competitor Monitor Assistant", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_path = Path("static")
if static_path.exists():
    app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root() -> FileResponse:
    index = Path("static/index.html")
    if not index.exists():
        raise HTTPException(status_code=404, detail="UI не найден")
    return FileResponse(index)


@app.post("/analyze_text", response_model=TextAnalysisResponse)
async def analyze_text(payload: TextAnalysisRequest) -> TextAnalysisResponse:
    try:
        analysis = await gigachat_client.analyze_text(payload.text)
        history_store.add(
            HistoryItem(
                type="text",
                input_data={"text": payload.text},
                output_data=analysis.model_dump(mode="json"),
            )
        )
        return TextAnalysisResponse(success=True, analysis=analysis)
    except Exception as exc:
        return TextAnalysisResponse(success=False, error=str(exc))


@app.post("/analyze_image", response_model=ImageAnalysisResponse)
async def analyze_image(file: UploadFile = File(...)) -> ImageAnalysisResponse:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Нужен файл изображения")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Файл пустой")

    try:
        analysis = await gigachat_client.analyze_image(content, file.filename or "image.png")
        history_store.add(
            HistoryItem(
                type="image",
                input_data={"filename": file.filename, "content_type": file.content_type},
                output_data=analysis.model_dump(mode="json"),
            )
        )
        return ImageAnalysisResponse(success=True, analysis=analysis)
    except Exception as exc:
        return ImageAnalysisResponse(success=False, error=str(exc))


@app.post("/parse_demo", response_model=ParseDemoResponse)
async def parse_demo(payload: ParseDemoRequest) -> ParseDemoResponse:
    url = str(payload.url)
    try:
        try:
            parsed = await fetch_page_parts_selenium(url)
        except Exception:
            # Fallback на HTTP-парсер, если Selenium/драйвер недоступны.
            parsed = await fetch_page_parts(url)
        combined = (
            f"URL: {url}\n"
            f"Title: {parsed.get('title') or '-'}\n"
            f"H1: {parsed.get('h1') or '-'}\n"
            f"First paragraph: {parsed.get('first_paragraph') or '-'}\n"
            f"Top paragraphs: {parsed.get('top_paragraphs') or []}"
        )
        analysis = await gigachat_client.analyze_text(combined)
        parsed_content = ParsedContent(url=url, **parsed, analysis=analysis)
        history_store.add(
            HistoryItem(
                type="parse_demo",
                input_data={"url": url},
                output_data=parsed_content.model_dump(mode="json"),
            )
        )
        return ParseDemoResponse(success=True, parsed_content=parsed_content)
    except Exception as exc:
        parsed_content = ParsedContent(url=url, error=str(exc))
        return ParseDemoResponse(success=False, parsed_content=parsed_content, error=str(exc))


@app.get("/history", response_model=HistoryResponse)
async def get_history() -> HistoryResponse:
    try:
        items = history_store.read()
        return HistoryResponse(success=True, history=items)
    except Exception as exc:
        return HistoryResponse(success=False, error=str(exc))

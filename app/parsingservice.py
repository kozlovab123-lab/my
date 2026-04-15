import asyncio
from typing import Any

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from app.config import settings


def _safe_text(value: str | None, limit: int = 5000) -> str | None:
    if not value:
        return None
    cleaned = " ".join(value.split())
    return cleaned[:limit] if cleaned else None


def _collect_with_selenium(url: str) -> dict[str, Any]:
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument(f"user-agent={settings.parser_user_agent}")

    driver = webdriver.Chrome(options=options)
    try:
        driver.set_page_load_timeout(settings.parser_timeout + 10)
        driver.get(url)
        WebDriverWait(driver, settings.parser_timeout).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )

        html = driver.page_source
        soup = BeautifulSoup(html, "html.parser")

        title = soup.title.string.strip() if soup.title and soup.title.string else None
        h1_tag = soup.find("h1")
        p_tag = soup.find("p")

        paragraphs = [
            _safe_text(p.get_text(" ", strip=True), limit=1000)
            for p in soup.find_all("p")
        ]
        paragraphs = [p for p in paragraphs if p][:5]

        return {
            "title": _safe_text(title),
            "h1": _safe_text(h1_tag.get_text(" ", strip=True) if h1_tag else None),
            "first_paragraph": _safe_text(p_tag.get_text(" ", strip=True) if p_tag else None),
            "top_paragraphs": paragraphs,
        }
    finally:
        driver.quit()


async def fetch_page_parts_selenium(url: str) -> dict[str, Any]:
    return await asyncio.to_thread(_collect_with_selenium, url)

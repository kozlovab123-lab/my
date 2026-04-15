import httpx
from bs4 import BeautifulSoup

from app.config import settings


async def fetch_page_parts(url: str) -> dict[str, str | None]:
    headers = {"User-Agent": settings.parser_user_agent}
    async with httpx.AsyncClient(timeout=settings.parser_timeout, follow_redirects=True) as client:
        response = await client.get(url, headers=headers)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else None
    h1_tag = soup.find("h1")
    p_tag = soup.find("p")

    return {
        "title": h1_safe(title),
        "h1": h1_safe(h1_tag.get_text(strip=True) if h1_tag else None),
        "first_paragraph": h1_safe(p_tag.get_text(strip=True) if p_tag else None),
    }


def h1_safe(value: str | None) -> str | None:
    if not value:
        return None
    return value[:5000]

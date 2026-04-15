import base64
import os

from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    history_file: str = "history.json"
    max_history_items: int = 10

    parser_timeout: int = 10
    parser_user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"

    gigachat_oauth_url: str = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
    gigachat_chat_url: str = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
    gigachat_scope: str = "GIGACHAT_API_PERS"
    gigachat_model: str = "GigaChat-2-Max"
    gigachat_verify: str = "false"

    client_id: str = os.getenv("CLIENT_ID", "")
    client_secret: str = os.getenv("CLIENT_SECRET", "")
    gigachat_basic_auth: str = os.getenv("GIGACHAT_BASIC_AUTH", "")

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def ssl_verify(self) -> bool | str:
        raw = str(self.gigachat_verify).strip().lower()
        if raw in {"false", "0", "no", "off"}:
            return False
        if raw in {"true", "1", "yes", "on"}:
            return True
        return self.gigachat_verify

    @property
    def basic_auth(self) -> str:
        if self.gigachat_basic_auth:
            return self.gigachat_basic_auth
        if self.client_id and self.client_secret:
            payload = f"{self.client_id}:{self.client_secret}".encode("utf-8")
            return base64.b64encode(payload).decode("utf-8")
        return ""


settings = Settings()

from pydantic import BaseModel
import os

class Settings(BaseModel):
    database_path: str = os.getenv("AGIXAT_DB_PATH", "data/agixat.sqlite3")
    provider: str = os.getenv("AGIXAT_PROVIDER", "ollama")
    model: str = os.getenv("AGIXAT_MODEL", "qwen2.5:7b")
    base_url: str = os.getenv("AGIXAT_BASE_URL", "http://127.0.0.1:11434")
    api_key: str | None = os.getenv("AGIXAT_API_KEY")
    api_access_token: str | None = os.getenv("AGIXAT_API_ACCESS_TOKEN")
    request_timeout: float = float(os.getenv("AGIXAT_TIMEOUT", "90"))
    github_token: str | None = os.getenv("GITHUB_TOKEN")
    app_environment: str = os.getenv("AGIXAT_ENV", "development")

settings = Settings()

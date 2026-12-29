"""Application settings, read from environment variables or backend/.env."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent

FALLBACK_MESSAGE = (
    "I could not find sufficient information about this topic in the uploaded "
    "knowledge documents."
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env", extra="ignore", env_ignore_empty=True
    )

    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:1.5b"
    ollama_general_model: str = "llama3.2:3b"
    llm_api_key: str = ""
    llm_api_base_url: str = ""
    llm_api_model: str = ""

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chunk_size: int = 900
    chunk_overlap: int = 150
    top_k: int = 3
    min_similarity: float = 0.35
    general_answers: bool = True

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_mb: int = 25
    data_dir: Path = BACKEND_DIR / "data"
    knowledge_base_dir: Path = PROJECT_DIR / "knowledge_base"

    @property
    def upload_dir(self) -> Path:
        return self.data_dir / "uploads"


settings = Settings()

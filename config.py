"""Central environment configuration for the literature review application."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    xai_api_key: str = ""
    xai_base_url: str = "https://api.x.ai/v1"
    xai_model: str = ""
    openai_api_key: str = ""
    openai_base_url: str = ""
    openai_model: str = ""
    compatible_api_key: str = ""
    compatible_base_url: str = ""
    compatible_model: str = ""
    ollama_api_key: str = "ollama"
    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "llama3.2:1b"
    llm_temperature: float = Field(default=0.1, ge=0, le=2)
    llm_max_output_tokens: int = Field(default=4096, ge=128, le=32768)
    llm_timeout_seconds: int = Field(default=60, ge=5, le=600)
    llm_retries: int = Field(default=2, ge=0, le=8)
    api_base_url: str = "http://127.0.0.1:8000"
    app_api_token: str = ""
    llm_provider: str = "xai"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    reranker_model: str = ""
    chunk_words: int = Field(default=350, ge=50, le=2000)
    chunk_overlap_words: int = Field(default=50, ge=0, le=500)
    chroma_persist_directory: Path = Path("./data/chroma_db")
    database_url: str = "sqlite:///./data/research.db"
    max_upload_size_mb: int = Field(default=25, ge=1, le=250)
    max_subqueries: int = Field(default=8, ge=1, le=20)
    retrieval_top_k: int = Field(default=10, ge=1, le=100)
    final_top_k: int = Field(default=5, ge=1, le=50)
    min_similarity: float = Field(default=0.15, ge=0, le=1)
    max_passages_per_paper: int = Field(default=3, ge=1, le=20)
    log_level: str = "INFO"

    @model_validator(mode="after")
    def validate_chunk_overlap(self):
        if self.chunk_overlap_words >= self.chunk_words:
            raise ValueError("CHUNK_OVERLAP_WORDS must be smaller than CHUNK_WORDS")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


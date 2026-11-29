"""Runtime configuration, loaded from environment variables (.env supported)."""

from __future__ import annotations

import os
from dataclasses import dataclass, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

try:  # optional dependency, we degrade gracefully without it
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except Exception:  # pragma: no cover - dotenv is optional
    pass


def _str(key: str, default: str) -> str:
    value = os.getenv(key)
    return default if value is None or value.strip() == "" else value.strip()


def _int(key: str, default: int) -> int:
    try:
        return int(_str(key, str(default)))
    except ValueError:
        return default


def _float(key: str, default: float) -> float:
    try:
        return float(_str(key, str(default)))
    except ValueError:
        return default


def _bool(key: str, default: bool) -> bool:
    return _str(key, "1" if default else "0").lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    ollama_host: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen3:4b-instruct-2507-q4_K_M"
    embed_model: str = "bge-m3"

    num_ctx: int = 4096
    temperature: float = 0.2
    max_tokens: int = 1024

    top_k: int = 6
    overview_chunks: int = 8
    min_score: float = 0.45
    chunk_size: int = 1400
    chunk_overlap: int = 320
    min_chunk_chars: int = 180
    rewrite_followups: bool = True

    data_dir: Path = ROOT / "data"

    @property
    def pdf_dir(self) -> Path:
        return self.data_dir / "pdfs"

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"

    @property
    def index_dir(self) -> Path:
        return self.data_dir / "index"

    @property
    def collection_name(self) -> str:
        return "pdf_chunks"

    def ensure_dirs(self) -> None:
        for path in (self.pdf_dir, self.chroma_dir, self.index_dir):
            path.mkdir(parents=True, exist_ok=True)


def load_settings(**overrides) -> Settings:
    """Build settings from env vars, then apply explicit overrides."""

    base = Settings(
        ollama_host=_str("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/"),
        llm_model=_str("LLM_MODEL", "qwen3:4b-instruct-2507-q4_K_M"),
        embed_model=_str("EMBED_MODEL", "bge-m3"),
        num_ctx=_int("NUM_CTX", 4096),
        temperature=_float("TEMPERATURE", 0.2),
        max_tokens=_int("MAX_TOKENS", 1024),
        top_k=_int("TOP_K", 6),
        overview_chunks=_int("OVERVIEW_CHUNKS", 8),
        min_score=_float("MIN_SCORE", 0.45),
        chunk_size=_int("CHUNK_SIZE", 1400),
        chunk_overlap=_int("CHUNK_OVERLAP", 320),
        min_chunk_chars=_int("MIN_CHUNK_CHARS", 180),
        rewrite_followups=_bool("REWRITE_FOLLOWUPS", True),
        data_dir=Path(_str("DATA_DIR", str(ROOT / "data"))),
    )
    if not base.data_dir.is_absolute():
        base = replace(base, data_dir=ROOT / base.data_dir)
    if overrides:
        base = replace(base, **overrides)
    return base

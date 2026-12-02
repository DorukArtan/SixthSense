"""Runtime settings read from the environment (.env is loaded by app.py)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    db_path: Path = ROOT / "data" / "rowsetta.sqlite"
    glossary_path: Path = ROOT / "config" / "glossary_tr.json"
    backend: str = "ollama"  # "ollama" (method D) or "gemini" (method E)
    ollama_host: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5-coder:7b-instruct-q4_K_M"  # chosen in the 28 Nov pilot (docs/architecture.md)
    gemini_model: str = "gemini-3.5-flash-lite"  # free tier on 29 Nov: 15 RPM, 500 RPD (AI Studio > Rate Limit)
    gemini_api_key: str | None = field(default=None, repr=False)
    sql_timeout_s: float = 3.0
    max_rows: int = 200
    model_timeout_s: float = 60.0
    ollama_stream: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        defaults = cls()
        # An empty value (e.g. `GEMINI_MODEL=` copied from .env.example) keeps the default.
        return cls(
            db_path=Path(os.getenv("ROWSETTA_DB") or defaults.db_path),
            backend=os.getenv("ROWSETTA_BACKEND") or defaults.backend,
            ollama_host=os.getenv("OLLAMA_HOST") or defaults.ollama_host,
            ollama_model=os.getenv("OLLAMA_MODEL") or defaults.ollama_model,
            gemini_model=os.getenv("GEMINI_MODEL") or defaults.gemini_model,
            gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
        )

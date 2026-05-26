"""Load Phase 4 configuration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

PHASE4_ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = PHASE4_ROOT / "config.yaml"


@dataclass(frozen=True)
class GroqConfig:
    groq_model: str = "llama-3.3-70b-versatile"
    temperature: float = 0.2
    max_tokens: int = 2048
    top_k: int = 10
    max_candidates_for_llm: int = 80
    retry_on_parse_failure: bool = True


def load_config(path: Path | None = None) -> GroqConfig:
    path = path or DEFAULT_CONFIG_PATH
    if not path.exists():
        return GroqConfig()

    try:
        import yaml
    except ImportError:
        return GroqConfig()

    raw: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return GroqConfig(
        groq_model=str(raw.get("groq_model", GroqConfig.groq_model)),
        temperature=float(raw.get("temperature", 0.2)),
        max_tokens=int(raw.get("max_tokens", 2048)),
        top_k=int(raw.get("top_k", 10)),
        max_candidates_for_llm=int(raw.get("max_candidates_for_llm", 80)),
        retry_on_parse_failure=bool(raw.get("retry_on_parse_failure", True)),
    )

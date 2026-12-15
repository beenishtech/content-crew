"""Runtime settings, read from environment variables (or a .env file)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

MAX_TOPIC_LENGTH = 200


@dataclass(frozen=True)
class Settings:
    model: str = "gpt-4o-mini"
    temperature: float = 0.4
    serper_api_key: str | None = None
    output_dir: Path = Path("outputs")
    verbose: bool = False
    # Used when the provider is overloaded (503) or rate-limited (429).
    fallback_models: tuple[str, ...] = ()
    max_retries: int = 3
    retry_delay: float = 20.0

    @classmethod
    def from_env(cls) -> "Settings":
        try:
            from dotenv import load_dotenv

            load_dotenv(override=True)
        except ImportError:  # python-dotenv is optional at runtime
            pass

        fallbacks = tuple(m.strip() for m in os.getenv("MODEL_FALLBACKS", "").split(",") if m.strip())
        return cls(
            model=os.getenv("MODEL", cls.model),
            temperature=float(os.getenv("TEMPERATURE", cls.temperature)),
            serper_api_key=os.getenv("SERPER_API_KEY") or None,
            output_dir=Path(os.getenv("OUTPUT_DIR", str(cls.output_dir))),
            verbose=os.getenv("VERBOSE", "false").lower() in {"1", "true", "yes"},
            fallback_models=fallbacks,
            max_retries=max(1, int(os.getenv("MAX_RETRIES", cls.max_retries))),
            retry_delay=float(os.getenv("RETRY_DELAY", cls.retry_delay)),
        )


def validate_topic(topic: str) -> str:
    """Return a cleaned topic or raise ValueError if it is unusable."""
    cleaned = " ".join((topic or "").split())
    if not cleaned:
        raise ValueError("Topic must not be empty.")
    if len(cleaned) > MAX_TOPIC_LENGTH:
        raise ValueError(f"Topic is too long (max {MAX_TOPIC_LENGTH} characters).")
    return cleaned
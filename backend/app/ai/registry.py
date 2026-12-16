"""Chooses mock or real implementation for each AI component. Controlled from .env (see .env.example)."""
import json
import logging
from functools import lru_cache
from pathlib import Path

from ..config import Settings, get_settings
from .interfaces import AIModels

log = logging.getLogger(__name__)
LABELS_FILE = Path(__file__).with_name("labels.json")
COMPONENTS = ("damage_detector", "restorer", "enhancer", "recognizer")


def get_model_sources(settings: Settings) -> dict[str, str]:
    sources = {}
    for comp in COMPONENTS:
        mode = (getattr(settings, f"ai_{comp}") or settings.ai_provider).lower()
        if mode not in {"mock", "real"}:
            raise ValueError(f"Invalid AI mode '{mode}' for {comp}. Use 'mock' or 'real'.")
        sources[comp] = mode
    return sources


def load_labels() -> list[str]:
    return json.loads(LABELS_FILE.read_text(encoding="utf-8"))


def build_models(settings: Settings) -> AIModels:
    parts = {}
    sources = get_model_sources(settings)
    for comp, mode in sources.items():
        if mode == "mock":
            if settings.environment.lower() != "testing":
                raise ValueError(
                    "Mock AI providers are test-only. Configure real models before processing uploads."
                )
            from .providers import mock as provider
            parts[comp] = getattr(provider, f"build_{comp}")()
        elif mode == "real":
            from .providers import real as provider
            parts[comp] = getattr(provider, f"build_{comp}")(settings.ai_weights_dir)
    log.info("AI components: %s", sources)
    return AIModels(sources=sources, **parts)


@lru_cache
def get_models() -> AIModels:
    """Models are built once (lazy, on first use) and then reused for every request."""
    return build_models(get_settings())


def reset_models() -> None:  # used by tests
    get_models.cache_clear()

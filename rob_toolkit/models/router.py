from enum import Enum
from pathlib import Path
from typing import Optional

from config import settings
from rob_toolkit.models.exceptions import ModelQueryError
from rob_toolkit.utils.helpers import logger


class ModelBackend(str, Enum):
    LOCAL = "local"
    CLOUD = "cloud"


class CloudProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    MUSE = "muse"


def get_available_backends() -> list[ModelBackend]:
    backends = [ModelBackend.LOCAL]
    if (
        settings.OPENAI_API_KEY
        or settings.ANTHROPIC_API_KEY
        or settings.GOOGLE_API_KEY
        or settings.OPENCODE_API_KEY
    ):
        backends.append(ModelBackend.CLOUD)
    return backends


def query_model(
    prompt: str,
    image_paths: Optional[list[str | Path]] = None,
    backend: Optional[ModelBackend | str] = None,
    provider: Optional[CloudProvider | str] = None,
    model_name: Optional[str] = None,
    temperature: Optional[float] = None,
    api_key: Optional[str] = None,
) -> str:
    resolved_backend = (
        ModelBackend(backend) if backend is not None else ModelBackend(settings.VISION_MODE)
    )
    if resolved_backend == ModelBackend.LOCAL:
        from rob_toolkit.models.local import query_ollama

        try:
            return query_ollama(
                prompt,
                image_paths=image_paths,
                model_name=model_name,
                temperature=temperature,
            )
        except Exception as e:
            logger.error(f"Local model query failed: {e}")
            raise ModelQueryError(str(e)) from e

    resolved_provider = (
        CloudProvider(provider)
        if provider is not None
        else CloudProvider(settings.CLOUD_PROVIDER)
    )
    from rob_toolkit.models.cloud import (
        query_claude,
        query_gemini,
        query_muse,
        query_openai,
    )

    try:
        if resolved_provider == CloudProvider.OPENAI:
            return query_openai(
                prompt,
                image_paths=image_paths,
                model_name=model_name,
                temperature=temperature,
                api_key=api_key,
            )
        if resolved_provider == CloudProvider.ANTHROPIC:
            return query_claude(
                prompt,
                image_paths=image_paths,
                model_name=model_name,
                temperature=temperature,
                api_key=api_key,
            )
        if resolved_provider == CloudProvider.GEMINI:
            return query_gemini(
                prompt,
                image_paths=image_paths,
                model_name=model_name,
                temperature=temperature,
                api_key=api_key,
            )
        return query_muse(
            prompt,
            image_paths=image_paths,
            model_name=model_name,
            api_key=api_key,
        )
    except Exception as e:
        logger.error(f"Cloud model ({resolved_provider.value}) query failed: {e}")
        raise ModelQueryError(str(e)) from e

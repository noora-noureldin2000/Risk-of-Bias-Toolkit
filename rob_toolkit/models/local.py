import base64
from pathlib import Path
from typing import Optional

import ollama

from config import settings
from rob_toolkit.utils.helpers import logger


def _encode_image(image_path: str | Path) -> str:
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def query_ollama(
    prompt: str,
    image_paths: Optional[list[str | Path]] = None,
    model_name: Optional[str] = None,
    temperature: Optional[float] = None,
) -> str:
    model = model_name or settings.OLLAMA_MODEL
    temp = settings.TEMPERATURE if temperature is None else temperature
    messages: list[dict] = [{"role": "user", "content": prompt}]

    if image_paths:
        messages[0]["images"] = [_encode_image(p) for p in image_paths]

    logger.info(f"Querying Ollama model: {model}")
    options = {} if temp < 0 else {"temperature": temp}
    response = ollama.chat(
        model=model,
        messages=messages,
        options=options,
    )
    return response["message"]["content"]

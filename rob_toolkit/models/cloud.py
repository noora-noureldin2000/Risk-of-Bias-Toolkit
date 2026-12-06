import base64
from pathlib import Path
from typing import Optional

from config import settings
from rob_toolkit.utils.helpers import logger


def _encode_image(image_path: str | Path) -> str:
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def _infer_media_type(path: str | Path) -> str:
    ext = Path(path).suffix.lower()
    mapping = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }
    return mapping.get(ext, "image/png")


def query_openai(
    prompt: str,
    image_paths: Optional[list[str | Path]] = None,
    model_name: Optional[str] = None,
    temperature: Optional[float] = None,
    api_key: Optional[str] = None,
) -> str:
    from openai import OpenAI

    key = api_key or settings.OPENAI_API_KEY
    if not key:
        raise ValueError("OPENAI_API_KEY must be set to use OpenAI")

    model = model_name or settings.OPENAI_MODEL
    temp = settings.TEMPERATURE if temperature is None else temperature
    client = OpenAI(api_key=key)

    content: list[dict] = [{"type": "text", "text": prompt}]
    if image_paths:
        for img_path in image_paths:
            b64 = _encode_image(img_path)
            media_type = _infer_media_type(img_path)
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{media_type};base64,{b64}"},
                }
            )

    logger.info(f"Querying OpenAI model: {model}")
    kwargs: dict = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
    }
    if temp >= 0:
        kwargs["temperature"] = temp

    response = client.chat.completions.create(**kwargs)
    return response.choices[0].message.content or ""


def query_claude(
    prompt: str,
    image_paths: Optional[list[str | Path]] = None,
    model_name: Optional[str] = None,
    temperature: Optional[float] = None,
    api_key: Optional[str] = None,
) -> str:
    import anthropic

    key = api_key or settings.ANTHROPIC_API_KEY
    if not key:
        raise ValueError("ANTHROPIC_API_KEY must be set to use Anthropic Claude")

    model = model_name or settings.CLAUDE_MODEL
    temp = settings.TEMPERATURE if temperature is None else temperature
    client = anthropic.Anthropic(api_key=key)
    content_blocks: list[dict] = [{"type": "text", "text": prompt}]

    if image_paths:
        for img_path in image_paths:
            b64 = _encode_image(img_path)
            media_type = _infer_media_type(img_path)
            content_blocks.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": b64,
                    },
                }
            )

    logger.info(f"Querying Claude model: {model}")
    kwargs: dict = {
        "model": model,
        "max_tokens": 8192,
        "messages": [{"role": "user", "content": content_blocks}],
    }
    if temp >= 0:
        kwargs["temperature"] = temp
    response = client.messages.create(**kwargs)
    return response.content[0].text


def query_gemini(
    prompt: str,
    image_paths: Optional[list[str | Path]] = None,
    model_name: Optional[str] = None,
    temperature: Optional[float] = None,
    api_key: Optional[str] = None,
) -> str:
    from google import genai
    from google.genai import types

    key = api_key or settings.GOOGLE_API_KEY
    if not key:
        raise ValueError("GOOGLE_API_KEY must be set to use Google Gemini")

    model = model_name or settings.GEMINI_MODEL
    temp = settings.TEMPERATURE if temperature is None else temperature
    client = genai.Client(api_key=key)
    contents: list = [prompt]
    if image_paths:
        from PIL import Image

        for img_path in image_paths:
            contents.append(Image.open(img_path))

    logger.info(f"Querying Gemini model: {model}")
    cfg = types.GenerateContentConfig(temperature=temp) if temp >= 0 else None
    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=cfg,
    )
    return response.text or ""


def query_muse(
    prompt: str,
    image_paths: Optional[list[str | Path]] = None,
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
) -> str:
    """Query Muse Spark via the OpenCode Go subscription (Responses API)."""
    import httpx

    key = api_key or settings.OPENCODE_API_KEY
    if not key:
        raise ValueError("OPENCODE_API_KEY must be set to use Muse")

    content: list[dict] = [{"type": "input_text", "text": prompt}]
    if image_paths:
        for img_path in image_paths:
            b64 = _encode_image(img_path)
            media_type = _infer_media_type(img_path)
            content.append(
                {
                    "type": "input_image",
                    "image_url": f"data:{media_type};base64,{b64}",
                }
            )

    model = model_name or settings.OPENCODE_MODEL
    base = settings.OPENCODE_API_BASE.rstrip("/")
    logger.info(f"Querying Muse model: {model} via OpenCode Go")
    with httpx.Client(timeout=600.0) as client:
        response = client.post(
            f"{base}/responses",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": model,
                "input": [{"role": "user", "content": content}],
                "max_output_tokens": 8192,
            },
        )
        response.raise_for_status()
        data = response.json()

    return _parse_responses_output(data)


def _parse_responses_output(data: dict) -> str:
    texts: list[str] = []
    output = data.get("output")
    if isinstance(output, list):
        for item in output:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "message":
                for part in item.get("content") or []:
                    if (
                        isinstance(part, dict)
                        and part.get("type") == "output_text"
                        and part.get("text")
                    ):
                        texts.append(part["text"])
            elif isinstance(item.get("text"), str) and item["text"]:
                texts.append(item["text"])
    if texts:
        return "".join(texts)
    if isinstance(data.get("output_text"), str) and data["output_text"]:
        return data["output_text"]
    choices = data.get("choices") or []
    if choices:
        message = choices[0].get("message") or {}
        content = message.get("content")
        if isinstance(content, str) and content:
            return content
        if isinstance(content, list):
            joined = "".join(
                part.get("text", "") for part in content if isinstance(part, dict)
            )
            if joined:
                return joined
    raise ValueError(f"Muse response contained no text output: {data}")

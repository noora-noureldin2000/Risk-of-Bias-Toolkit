import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # Model / Provider selection: "local" (Ollama) or "cloud"
    VISION_MODE: str = os.getenv("VISION_MODE", "local")
    CLOUD_PROVIDER: str = os.getenv("CLOUD_PROVIDER", "openai")

    # Local Ollama
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen2.5vl:3b")
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")

    # OpenAI (from rob-luke/risk-of-bias)
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

    # Anthropic Claude
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    CLAUDE_MODEL: str = os.getenv("CLAUDE_MODEL", "claude-3-5-sonnet-20241022")

    # Google Gemini
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-pro-exp-03-25")

    # OpenCode Go / Muse Spark
    OPENCODE_API_KEY: str = os.getenv("OPENCODE_API_KEY", "") or os.getenv(
        "OPENCODE_GO_API_KEY", ""
    )
    OPENCODE_API_BASE: str = os.getenv(
        "OPENCODE_API_BASE", "https://opencode.ai/zen/go/v1"
    )
    OPENCODE_MODEL: str = os.getenv("OPENCODE_MODEL", "muse-spark-1.3-contributor")

    # Temperature (0.0 for deterministic, zero-hallucination assessment; <0 omits for reasoning models)
    TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.0"))

    # Directories
    BASE_DIR: Path = Path(__file__).parent
    OUTPUT_DIR: Path = Path(os.getenv("OUTPUT_DIR", str(BASE_DIR / "output")))
    MARKDOWN_DIR: Path = Path(os.getenv("MARKDOWN_DIR", str(OUTPUT_DIR / "markdown")))
    IMAGES_DIR: Path = Path(os.getenv("IMAGES_DIR", str(OUTPUT_DIR / "extracted_images")))
    RESULTS_DIR: Path = Path(os.getenv("RESULTS_DIR", str(OUTPUT_DIR / "results")))
    PLOTS_DIR: Path = Path(os.getenv("PLOTS_DIR", str(OUTPUT_DIR / "plots")))

    # OCR
    TESSERACT_CMD: str = os.getenv("TESSERACT_CMD", "tesseract")

    # R / robvis
    RSCRIPT_CMD: str = os.getenv("RSCRIPT_CMD", "Rscript")

    # Default official RoB 2.0 guidance PDF (if present in repo root)
    DEFAULT_ROB2_GUIDANCE: Optional[Path] = (
        BASE_DIR / "RoB_2.0_guidance_2019.pdf"
        if (BASE_DIR / "RoB_2.0_guidance_2019.pdf").exists()
        else None
    )

    def ensure_dirs(self) -> None:
        for d in [self.MARKDOWN_DIR, self.IMAGES_DIR, self.RESULTS_DIR, self.PLOTS_DIR]:
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()

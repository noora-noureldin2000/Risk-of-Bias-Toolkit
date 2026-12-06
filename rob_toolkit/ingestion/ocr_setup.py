import shutil
import subprocess
from dataclasses import dataclass

from config import settings
from rob_toolkit.utils.helpers import logger


@dataclass
class OcrPrerequisites:
    tesseract_path: str | None = None
    tesseract_version: str | None = None
    pytesseract_available: bool = False
    docling_ocr_engine: str = "unknown"
    ok: bool = False


def verify_ocr_prerequisites(tesseract_cmd: str | None = None) -> OcrPrerequisites:
    """Verify the local OCR stack and log how it is wired into the pipeline."""
    cmd = tesseract_cmd or settings.TESSERACT_CMD
    info = OcrPrerequisites()

    info.tesseract_path = shutil.which(cmd)
    if info.tesseract_path:
        try:
            proc = subprocess.run(
                [cmd, "--version"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            first_line = (proc.stdout or "").splitlines()
            info.tesseract_version = (
                first_line[0].strip() if first_line else "unknown version"
            )
        except Exception as e:
            logger.warning(f"Could not query Tesseract version: {e}")
    else:
        logger.warning(
            f"Tesseract binary '{cmd}' not found on PATH. "
            "Docling OCR, figure OCR and scanned-page OCR will be degraded. "
            "Install Tesseract or set TESSERACT_CMD in .env."
        )

    try:
        import pytesseract  # noqa: F401

        info.pytesseract_available = True
    except ImportError:
        logger.warning(
            "pytesseract is not installed. Figure OCR and scanned-page OCR will be skipped."
        )

    try:
        from docling.datamodel.pipeline_options import TesseractOcrOptions

        info.docling_ocr_engine = TesseractOcrOptions.__name__
    except ImportError:
        logger.warning("Docling not available; PyMuPDF fallback will be used if needed.")

    info.ok = bool(info.tesseract_path and info.pytesseract_available)
    logger.info(
        "OCR prerequisites: "
        f"tesseract={info.tesseract_version or 'MISSING'} "
        f"({info.tesseract_path or 'not on PATH'}), "
        f"pytesseract={'yes' if info.pytesseract_available else 'no'}, "
        f"docling_ocr_engine={info.docling_ocr_engine}"
    )
    return info

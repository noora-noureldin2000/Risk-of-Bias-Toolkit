from pathlib import Path

from config import settings
from rob_toolkit.utils.helpers import logger


class DoclingConverter:
    """High-fidelity PDF-to-Markdown + page-map + figure OCR converter.

    Uses Docling with TesseractOcrOptions and table structure matching so no
    line, table cell, or scanned page is missed. Falls back cleanly to PyMuPDF
    per-page extraction if Docling is unavailable.
    """

    def __init__(self, pdf_path: str | Path, use_docling: bool = True):
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {self.pdf_path}")

        self.doc_name = self.pdf_path.stem
        self.markdown_dir = settings.MARKDOWN_DIR / self.doc_name
        self.images_dir = settings.IMAGES_DIR / self.doc_name
        self.pagemap_path: Path | None = None
        self.figure_ocr_path: Path | None = None
        self.markdown_dir.mkdir(parents=True, exist_ok=True)
        self.images_dir.mkdir(parents=True, exist_ok=True)
        self.converter = self._init_docling() if use_docling else None

    def _init_docling(self):
        try:
            from docling.datamodel.base_models import InputFormat
            from docling.datamodel.pipeline_options import (
                PdfPipelineOptions,
                TesseractOcrOptions,
            )
            from docling.document_converter import DocumentConverter, PdfFormatOption

            pipeline_opts = PdfPipelineOptions(
                do_ocr=True,
                do_table_structure=True,
                table_structure_options={
                    "do_cell_matching": True,
                    "include_headers": True,
                },
            )
            pipeline_opts.ocr_options = TesseractOcrOptions(
                tesseract_cmd=settings.TESSERACT_CMD,
                lang="eng",
            )
            return DocumentConverter(
                format_options={
                    InputFormat.PDF: PdfFormatOption(
                        pipeline_options=pipeline_opts,
                    ),
                },
            )
        except Exception as e:
            logger.warning(f"Docling initialization skipped ({e}); will use PyMuPDF fallback.")
            return None

    def convert(self) -> str:
        from rob_toolkit.ingestion.ocr_setup import verify_ocr_prerequisites

        verify_ocr_prerequisites(settings.TESSERACT_CMD)
        logger.info(f"Converting PDF: {self.pdf_path}")

        md_path = self.markdown_dir / f"{self.doc_name}.md"
        if self.converter is not None:
            result = self.converter.convert(self.pdf_path)
            doc = result.document
            markdown_text = doc.export_to_markdown()
            image_map = self._extract_images(doc)
            markdown_text = self._rewrite_image_refs(markdown_text, image_map)
            md_path.write_text(markdown_text, encoding="utf-8")
            logger.info(f"Markdown saved: {md_path}")
            logger.info(f"Images extracted: {len(image_map)} to {self.images_dir}")
        else:
            markdown_text = self._fallback_pymupdf_markdown()
            md_path.write_text(markdown_text, encoding="utf-8")
            logger.info(f"Fallback Markdown saved: {md_path}")

        self._build_page_map()
        self._run_figure_ocr()
        return str(md_path)

    def _fallback_pymupdf_markdown(self) -> str:
        import fitz

        doc = fitz.open(str(self.pdf_path))
        pages = []
        for i, page in enumerate(doc):
            pages.append(f"## Page {i + 1}\n\n{page.get_text().strip()}")
        doc.close()
        return "\n\n".join(pages)

    def _build_page_map(self) -> None:
        try:
            from rob_toolkit.ingestion.page_mapper import PageMapper

            mapper = PageMapper(self.pdf_path, self.markdown_dir)
            self.pagemap_path = mapper.build()
        except Exception as e:
            logger.warning(f"Page mapping skipped (non-fatal): {e}")
            self.pagemap_path = None

    def _run_figure_ocr(self) -> None:
        try:
            from rob_toolkit.ingestion.figure_ocr import run_figure_ocr

            self.figure_ocr_path = run_figure_ocr(self.images_dir, self.doc_name)
        except Exception as e:
            logger.warning(f"Figure OCR skipped (non-fatal): {e}")
            self.figure_ocr_path = None

    def _extract_images(self, doc) -> dict[str, str]:
        image_counter = 0
        image_map: dict[str, str] = {}
        for element, _level in doc.iterate_items():
            image_ref = getattr(element, "image", None)
            if image_ref is None or not image_ref.uri:
                continue
            try:
                pil_image = image_ref.get_image(doc)
                if pil_image is None:
                    continue
                image_counter += 1
                filename = f"fig_{image_counter:04d}.png"
                filepath = self.images_dir / filename
                pil_image.save(str(filepath))
                image_map[image_ref.uri] = (
                    f"../extracted_images/{self.doc_name}/{filename}"
                )
            except (IOError, OSError, ValueError) as e:
                logger.warning(f"Failed to extract image at element {element}: {e}")
        return image_map

    @staticmethod
    def _rewrite_image_refs(markdown: str, image_map: dict[str, str]) -> str:
        for original_uri, local_path in image_map.items():
            markdown = markdown.replace(original_uri, local_path)
        return markdown

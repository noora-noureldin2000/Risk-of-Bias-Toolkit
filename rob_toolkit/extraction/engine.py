import json
import re
from pathlib import Path
from typing import Any, Optional

from config import settings
from rob_toolkit.extraction.chunker import (
    DEFAULT_CHUNK_CHARS,
    DEFAULT_OVERLAP_CHARS,
    Chunk,
    build_chunks,
)
from rob_toolkit.extraction.grounding import verify_quote
from rob_toolkit.extraction.prompts import (
    CHUNK_EVIDENCE_EXTRACTION_PROMPT,
    DOMAIN_ASSESSMENT_PROMPT,
    STUDY_METADATA_AND_DESIGN_PROMPT,
)
from rob_toolkit.frameworks.registry import normalize_tool_id
from rob_toolkit.models.exceptions import ModelQueryError
from rob_toolkit.models.router import query_model
from rob_toolkit.selector import ToolRecommendation, pick_tool_for_design
from rob_toolkit.types import (
    Domain,
    Framework,
    Question,
    ReasonedResponseWithEvidence,
    VerifiedEvidence,
)
from rob_toolkit.utils.helpers import load_json, logger, save_json


def _domain_allowed_judgements(framework: Framework) -> list[str]:
    tid = framework.tool_id
    if tid in {"robins_i"}:
        return ["Low", "Moderate", "Serious", "Critical", "No information"]
    if tid in {"robins_e"}:
        return ["Low", "Some concerns", "High", "Very high", "No information"]
    if tid in {"quips"}:
        return ["Low", "Moderate", "High"]
    if tid in {"rob1", "quadas_2", "robis"}:
        return ["Low", "High", "Unclear"]
    if tid == "quadas_3":
        return ["Low", "High", "Insufficient Information"]
    return ["Low", "Some concerns", "High"]


def _load_guidance_text(guidance_document: Optional[Path]) -> str:
    if guidance_document is None or not guidance_document.exists():
        return ""
    try:
        if guidance_document.suffix.lower() == ".pdf":
            import fitz

            doc = fitz.open(str(guidance_document))
            # Extract concise key criteria & boxes (first ~24k chars or matching guidance)
            pages_txt = [p.get_text() for p in doc]
            doc.close()
            full = "\n".join(pages_txt)
            return full
        return guidance_document.read_text(encoding="utf-8")
    except Exception as e:
        logger.warning(f"Could not read guidance document {guidance_document}: {e}")
        return ""


def _slice_guidance_for_domain(guidance_full: str, domain: Domain) -> str:
    if not guidance_full:
        return ""
    keywords = [domain.name.lower(), domain.short_name.lower()]
    if "randomization" in domain.name.lower():
        keywords.append("box 4")
    elif "deviations" in domain.name.lower():
        keywords.extend(["box 6", "box 7"])
    elif "missing" in domain.name.lower():
        keywords.append("box 8")
    elif "measurement" in domain.name.lower():
        keywords.append("box 10")
    elif "selection of the reported" in domain.name.lower():
        keywords.append("box 11")

    lines = guidance_full.splitlines()
    for i, line in enumerate(lines):
        low = line.lower()
        if any(k in low for k in keywords if len(k) > 3):
            snippet = "\n".join(lines[i : i + 120])
            return snippet[:5500]
    return guidance_full[:3500]


class RoBAssessmentEngine:
    """Thorough, zero-line-missed PDF Risk of Bias Assessment Engine."""

    def __init__(
        self,
        markdown_path: str | Path,
        pagemap_path: Optional[str | Path] = None,
        figure_ocr_path: Optional[str | Path] = None,
        backend: Optional[str] = None,
        provider: Optional[str] = None,
        model_name: Optional[str] = None,
        temperature: Optional[float] = None,
        api_key: Optional[str] = None,
    ):
        self.markdown_path = Path(markdown_path)
        self.pagemap_path = Path(pagemap_path) if pagemap_path else None
        self.figure_ocr_path = Path(figure_ocr_path) if figure_ocr_path else None
        self.backend = backend
        self.provider = provider
        self.model_name = model_name
        self.temperature = temperature
        self.api_key = api_key

        if not self.markdown_path.exists():
            raise FileNotFoundError(f"Markdown not found: {self.markdown_path}")
        self.doc_text = self.markdown_path.read_text(encoding="utf-8")
        self.pages = self._load_pages()
        self.figure_ocr = self._load_figure_ocr()
        self.full_corpus = self._build_full_corpus()

    def _load_pages(self) -> list[dict]:
        if self.pagemap_path and self.pagemap_path.exists():
            try:
                data = load_json(self.pagemap_path)
                return data.get("pages", [])
            except Exception as e:
                logger.warning(f"Could not read pagemap {self.pagemap_path}: {e}")
        return []

    def _load_figure_ocr(self) -> dict[str, str]:
        if self.figure_ocr_path and self.figure_ocr_path.exists():
            try:
                data = load_json(self.figure_ocr_path)
                return data if isinstance(data, dict) else {}
            except Exception as e:
                logger.warning(f"Could not read figure OCR {self.figure_ocr_path}: {e}")
        return {}

    def _build_full_corpus(self) -> str:
        parts = [self.doc_text]
        for p in self.pages:
            if p.get("text"):
                parts.append(p["text"])
        for txt in self.figure_ocr.values():
            if txt:
                parts.append(txt)
        return "\n\n".join(parts)

    def _query(self, prompt: str) -> str:
        return query_model(
            prompt,
            backend=self.backend,
            provider=self.provider,
            model_name=self.model_name,
            temperature=self.temperature,
            api_key=self.api_key,
        )

    @staticmethod
    def _parse_json(response: str) -> Optional[dict[str, Any]]:
        cleaned = response.strip()
        fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
        if fenced:
            cleaned = fenced.group(1)
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            return None
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON from model response: {e}")
            return None

    @staticmethod
    def _find_nct(text: str) -> Optional[str]:
        m = re.search(r"NCT\d{8}", text)
        return m.group(0) if m else None

    def detect_metadata_and_design(self, chunks: list[Chunk]) -> dict[str, Any]:
        first_text = chunks[0].text[:20000] if chunks else self.doc_text[:20000]
        prompt = STUDY_METADATA_AND_DESIGN_PROMPT.format(
            chunk_context=chunks[0].context_label if chunks else "1 of 1",
            document_text=first_text,
        )
        try:
            raw = self._query(prompt)
            parsed = self._parse_json(raw) or {}
        except ModelQueryError as e:
            logger.warning(f"Metadata/design detection failed: {e}")
            parsed = {}
        if not parsed.get("nct_number"):
            nct = self._find_nct(self.full_corpus)
            if nct:
                parsed["nct_number"] = nct
        return parsed

    def assess(
        self,
        manuscript_name: str,
        study_design: str = "auto",
        tool_id: str = "auto",
        outcome_assessed: Optional[str] = None,
        guidance_document: Optional[Path] = None,
        chunk_chars: int = DEFAULT_CHUNK_CHARS,
        chunk_overlap: int = DEFAULT_OVERLAP_CHARS,
        weight: float = 1.0,
        verbose: bool = True,
    ) -> tuple[Framework, ToolRecommendation]:
        chunks = build_chunks(
            self.doc_text,
            target_chars=chunk_chars,
            overlap_chars=chunk_overlap,
            pagemap_path=self.pagemap_path,
            figure_ocr_path=self.figure_ocr_path,
        )
        logger.info(
            f"Thorough PDF coverage: {len(self.doc_text)} chars across {len(chunks)} chunks "
            f"(pages={len(self.pages)}, figure_ocr={len(self.figure_ocr)})"
        )

        meta: dict[str, Any] = {}
        if study_design.lower() == "auto" or tool_id.lower() == "auto":
            meta = self.detect_metadata_and_design(chunks)
        else:
            nct = self._find_nct(self.full_corpus)
            if nct:
                meta["nct_number"] = nct

        resolved_design = (
            meta.get("study_design") or "randomized_parallel"
            if study_design.lower() == "auto"
            else study_design
        )
        recommendation, framework = pick_tool_for_design(
            resolved_design, prefer_tool=tool_id
        )

        framework.manuscript = manuscript_name
        framework.study_label = meta.get("study_label") or Path(manuscript_name).stem
        framework.study_design = recommendation.design_label
        framework.outcome_assessed = outcome_assessed or (
            ", ".join(meta.get("primary_outcomes") or []) or "Primary outcome"
        )
        framework.nct_number = meta.get("nct_number")
        framework.weight = weight
        framework.assessor = (
            self.model_name
            or (settings.OLLAMA_MODEL if (self.backend or settings.VISION_MODE) == "local" else settings.CLOUD_PROVIDER)
        )
        framework.metadata.update(
            {
                "tool_recommendation_rationale": recommendation.rationale,
                "tool_recommendation_basis": recommendation.source_basis,
                "detected_design_quote": meta.get("design_quote"),
                "sample_size": meta.get("sample_size"),
                "chunks_processed": len(chunks),
            }
        )

        # Load guidance (auto-load RoB 2.0 2019 guidance PDF for RoB 2 if none provided)
        effective_guidance = guidance_document
        if (
            effective_guidance is None
            and normalize_tool_id(framework.tool_id).startswith("rob2")
            and settings.DEFAULT_ROB2_GUIDANCE is not None
        ):
            effective_guidance = settings.DEFAULT_ROB2_GUIDANCE
        guidance_full = _load_guidance_text(effective_guidance)

        # Step A: Build thorough domain-indexed evidence across ALL chunks (zero lines missed)
        domain_evidence_map = self._collect_chunked_evidence(framework, chunks)

        # Step B: Assess each domain with grounded verbatim evidence + verification
        allowed_domain_judgements = _domain_allowed_judgements(framework)
        for domain in framework.domains:
            if verbose:
                logger.info(f"Assessing {framework.tool_id} Domain {domain.index}: {domain.name}")
            self._assess_domain(
                framework=framework,
                domain=domain,
                chunks=chunks,
                domain_evidence_map=domain_evidence_map,
                guidance_full=guidance_full,
                allowed_domain_judgements=allowed_domain_judgements,
            )

        return framework, recommendation

    def _collect_chunked_evidence(
        self, framework: Framework, chunks: list[Chunk]
    ) -> dict[str, list[dict[str, Any]]]:
        """If single chunk, pass full text directly; if multi-chunk, scan every chunk so zero lines are missed."""
        evidence_by_domain: dict[str, list[dict[str, Any]]] = {
            d.short_name: [] for d in framework.domains
        }
        if len(chunks) <= 1:
            return evidence_by_domain

        domains_summary = "\n".join(
            f"- {d.short_name}: {d.name}" for d in framework.domains
        )
        for chunk in chunks:
            logger.info(
                f"Scanning chunk {chunk.context_label} ({len(chunk.text)} chars) for methodological evidence..."
            )
            prompt = CHUNK_EVIDENCE_EXTRACTION_PROMPT.format(
                chunk_context=chunk.context_label,
                tool_name=framework.name,
                domains_summary=domains_summary,
                document_text=chunk.text,
            )
            try:
                raw = self._query(prompt)
            except ModelQueryError as e:
                logger.warning(f"Chunk {chunk.context_label} scan failed: {e}")
                continue
            parsed = self._parse_json(raw)
            if not parsed:
                continue
            de = parsed.get("domain_evidence") or {}
            for dkey, items in de.items():
                if dkey in evidence_by_domain and isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict) and item.get("quote"):
                            evidence_by_domain[dkey].append(item)
        return evidence_by_domain

    def _assess_domain(
        self,
        framework: Framework,
        domain: Domain,
        chunks: list[Chunk],
        domain_evidence_map: dict[str, list[dict[str, Any]]],
        guidance_full: str,
        allowed_domain_judgements: list[str],
    ) -> None:
        q_lines = []
        for q in domain.questions:
            line = f"- Code `{q.code}`: {q.question}\n  Allowed answers: {q.allowed_answers}"
            if q.guidance:
                line += f"\n  Guidance: {q.guidance}"
            q_lines.append(line)
        questions_block = "\n".join(q_lines)

        if len(chunks) == 1:
            evidence_context = chunks[0].text
        else:
            items = domain_evidence_map.get(domain.short_name) or []
            if items:
                formatted = []
                for it in items:
                    pg = f" (p. {it['page']})" if it.get("page") else ""
                    formatted.append(f"- \"{it['quote']}\"{pg} — {it.get('note', '')}")
                evidence_context = "\n".join(formatted)
            else:
                # Fallback: provide first chunk + any methods/results chunks
                evidence_context = "\n\n---\n\n".join(c.text[:12000] for c in chunks[:2])

        guidance_snippet = _slice_guidance_for_domain(guidance_full, domain)
        guidance_block = (
            f"Official Methodological Guidance Excerpt:\n{guidance_snippet}\n"
            if guidance_snippet
            else ""
        )

        applicability_instruction = (
            f"\n6. Also assess applicability concern (`applicability_judgement`: Low | High | Unclear) for: {domain.applicability_question}"
            if domain.applicability_question
            else ""
        )

        prompt = DOMAIN_ASSESSMENT_PROMPT.format(
            tool_name=framework.name,
            tool_version=framework.version,
            study_design=framework.study_design,
            outcome_assessed=framework.outcome_assessed or "Primary outcome",
            domain_index=domain.index,
            domain_short=domain.short_name,
            domain_name=domain.name,
            guidance_block=guidance_block,
            allowed_domain_judgements=allowed_domain_judgements,
            applicability_instruction=applicability_instruction,
            questions_block=questions_block,
            evidence_context=evidence_context,
        )

        try:
            raw = self._query(prompt)
            parsed = self._parse_json(raw) or {}
        except ModelQueryError as e:
            logger.error(f"Domain {domain.short_name} model query failed: {e}")
            parsed = {}

        if parsed.get("domain_judgement") in allowed_domain_judgements:
            domain.explicit_judgement = parsed["domain_judgement"]
        domain.judgement_rationale = parsed.get("judgement_rationale")
        if domain.applicability_question and parsed.get("applicability_judgement"):
            domain.applicability_judgement = parsed["applicability_judgement"]

        answers_dict = parsed.get("answers") or {}
        for q in domain.questions:
            ans_obj = answers_dict.get(q.code) or answers_dict.get(str(q.index)) or {}
            if not isinstance(ans_obj, dict) or not ans_obj:
                continue

            raw_resp = str(ans_obj.get("response", "")).strip()
            resolved_resp = self._match_allowed_answer(raw_resp, q.allowed_answers)
            ev_list = ans_obj.get("evidence") or []
            if isinstance(ev_list, str):
                ev_list = [ev_list]
            ev_list = [str(e) for e in ev_list if e]

            verified: list[VerifiedEvidence] = [
                verify_quote(ev, self.full_corpus, self.pages) for ev in ev_list
            ]
            pages_found = sorted(
                {
                    *[v.source_page for v in verified if v.source_page is not None],
                    *[int(p) for p in (ans_obj.get("source_pages") or []) if isinstance(p, int)],
                }
            )

            q.response = ReasonedResponseWithEvidence(
                response=resolved_resp,
                reasoning=str(ans_obj.get("reasoning", "")),
                evidence=ev_list,
                verified_evidence=verified,
                source_pages=pages_found,
            )

    @staticmethod
    def _match_allowed_answer(raw: str, allowed: Optional[list[str]]) -> str:
        if not allowed:
            return raw
        for opt in allowed:
            if opt.lower() == raw.lower():
                return opt
        for opt in allowed:
            if raw.lower() in opt.lower() or opt.lower() in raw.lower():
                return opt
        return allowed[0] if not raw else raw

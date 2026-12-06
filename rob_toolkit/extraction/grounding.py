import re
from difflib import SequenceMatcher
from typing import Optional

from rob_toolkit.types import VerifiedEvidence

_NO_INFO_SENTINELS = (
    "no information",
    "not reported",
    "not mentioned",
    "not stated",
    "n/a",
    "not applicable",
    "none provided",
)


def normalize_for_match(text: str, keep_linebreak_hyphen: bool = False) -> str:
    """Normalize PDF artifacts (hyphenation across linebreaks, multiple spaces, curly quotes)."""
    text = text.replace("\u00ad", "")
    if keep_linebreak_hyphen:
        text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1-\2", text)
    else:
        text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text


def find_source_page(
    quote: str,
    pages: list[dict],
) -> Optional[int]:
    """Locate which PDF page (1-indexed) contains the quote."""
    if not quote or not pages:
        return None
    nq = normalize_for_match(quote)
    if len(nq) < 12:
        return None
    snippet = nq[:80]
    for page in pages:
        raw_pt = page.get("text") or ""
        if not raw_pt:
            continue
        pt1 = normalize_for_match(raw_pt, keep_linebreak_hyphen=False)
        pt2 = normalize_for_match(raw_pt, keep_linebreak_hyphen=True)
        if nq in pt1 or nq in pt2 or snippet in pt1 or snippet in pt2:
            return int(page["page"])
    # Fallback: check 6-word anchor windows
    words = nq.split()
    if len(words) >= 6:
        anchor = " ".join(words[:6])
        for page in pages:
            raw_pt = page.get("text") or ""
            if not raw_pt:
                continue
            pt1 = normalize_for_match(raw_pt, keep_linebreak_hyphen=False)
            pt2 = normalize_for_match(raw_pt, keep_linebreak_hyphen=True)
            if anchor in pt1 or anchor in pt2:
                return int(page["page"])
    return None


def verify_quote(
    quote: str,
    corpus_text: str,
    pages: Optional[list[dict]] = None,
) -> VerifiedEvidence:
    """Verify that an LLM-cited quote actually exists in the parsed PDF corpus.

    Prevents hallucinated citations by grading each quote:
    - exact: verbatim match after PDF whitespace/hyphen normalization
    - fuzzy: high-similarity token/substring match (score >= 0.72)
    - unverified: could not be located in the source text (potential hallucination)
    - not_applicable: explicit statement that the paper reported no information
    """
    cleaned = (quote or "").strip().strip('"').strip("'")
    if not cleaned:
        return VerifiedEvidence(
            quote="",
            verification_status="not_applicable",
            match_score=0.0,
        )

    low = cleaned.lower()
    if any(low.startswith(s) or low == s for s in _NO_INFO_SENTINELS):
        return VerifiedEvidence(
            quote=cleaned,
            verification_status="not_applicable",
            match_score=1.0,
        )

    norm_quote = normalize_for_match(cleaned)
    norm_corpus = normalize_for_match(corpus_text)
    norm_corpus_hyphen = normalize_for_match(corpus_text, keep_linebreak_hyphen=True)

    page_num = find_source_page(cleaned, pages or [])

    if norm_quote and (norm_quote in norm_corpus or norm_quote in norm_corpus_hyphen):
        return VerifiedEvidence(
            quote=cleaned,
            source_page=page_num,
            verification_status="exact",
            match_score=1.0,
        )

    # Check if quote is long and composed of multiple clauses (split on '...')
    parts = [p.strip() for p in norm_quote.split("...") if len(p.strip()) >= 15]
    if parts and all(p in norm_corpus for p in parts):
        return VerifiedEvidence(
            quote=cleaned,
            source_page=page_num,
            verification_status="exact",
            match_score=0.98,
        )

    # Sliding window fuzzy match over corpus tokens
    q_words = norm_quote.split()
    c_words = norm_corpus.split()
    best_ratio = 0.0
    if q_words and c_words:
        if len(q_words) <= 4 and " ".join(q_words) in norm_corpus:
            best_ratio = 1.0
        else:
            win = len(q_words)
            step = max(1, win // 4)
            # Quick anchor filter using any 4-gram from quote
            anchors = {
                " ".join(q_words[i : i + 4])
                for i in range(0, max(1, len(q_words) - 3))
            }
            candidate_starts: list[int] = []
            for idx in range(0, max(1, len(c_words) - 3)):
                if " ".join(c_words[idx : idx + 4]) in anchors:
                    candidate_starts.append(max(0, idx - 4))
            if not candidate_starts:
                candidate_starts = list(range(0, max(1, len(c_words) - win + 1), max(5, step)))
            for start in candidate_starts[:120]:
                segment = " ".join(c_words[start : start + win + 6])
                ratio = SequenceMatcher(None, norm_quote, segment).ratio()
                if ratio > best_ratio:
                    best_ratio = ratio
                if best_ratio >= 0.92:
                    break

    if best_ratio >= 0.72:
        return VerifiedEvidence(
            quote=cleaned,
            source_page=page_num,
            verification_status="fuzzy",
            match_score=round(best_ratio, 3),
        )

    return VerifiedEvidence(
        quote=cleaned,
        source_page=page_num,
        verification_status="unverified",
        match_score=round(best_ratio, 3),
    )

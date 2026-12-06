STUDY_METADATA_AND_DESIGN_PROMPT = """You are a clinical research methodologist. Inspect the parsed manuscript excerpt below and determine:
1. Short citation label for tables/plots (e.g. "Smith 2023")
2. Study design classification from this exact list:
   - "randomized_parallel" (individually randomized parallel-group RCT)
   - "randomized_cluster" (cluster-randomized or stepped-wedge trial)
   - "randomized_crossover" (randomized crossover trial)
   - "non_randomized_intervention" (non-randomized controlled study comparing interventions, NRSI)
   - "quasi_experimental" (quasi-experimental or single-arm pre-post study)
   - "observational_exposure" (observational cohort/study of environmental, occupational, dietary, or behavioral exposure)
   - "observational_cohort" (general prospective or retrospective cohort study)
   - "observational_case_control" (case-control study)
   - "observational_cross_sectional" (cross-sectional or prevalence study)
   - "diagnostic_accuracy" (diagnostic test accuracy study with index test & reference standard)
   - "prognostic" (prognostic factor or clinical prediction study)
   - "systematic_review" (systematic review or meta-analysis)
   - "qualitative" (qualitative research study)
3. Trial registration / NCT number if reported (else null)
4. Total sample size (integer if reported, else null)
5. Primary outcome(s) evaluated
6. Verbatim supporting quote from the manuscript justifying the study design.

NEVER invent or extrapolate facts not explicitly written in the text.

Manuscript excerpt (chunk {chunk_context}):
{document_text}

Respond with JSON ONLY:
{{
  "study_label": "FirstAuthor Year",
  "study_design": "one_of_the_keys_above",
  "design_rationale": "brief explanation",
  "design_quote": "verbatim quote from the text",
  "nct_number": "NCTxxxxxxxx or null",
  "sample_size": number_or_null,
  "primary_outcomes": ["outcome 1"]
}}
"""


CHUNK_EVIDENCE_EXTRACTION_PROMPT = """You are a meticulous systematic-review evidence extractor.
Your job is to read THIS ENTIRE CHUNK ({chunk_context}) line by line and extract EVERY verbatim methodological quote relevant to the Risk of Bias domains listed below, so that NO line in the PDF is overlooked and NO quote is hallucinated.

Rules:
1. Extract ONLY verbatim quotes copied character-for-character from the chunk text below. Do NOT paraphrase inside quotes.
2. Note the source page number if visible (or null).
3. Map each quote to the domain code(s) it informs (e.g. "D1", "D2", ...).
4. Include negative/absence observations only if explicitly stated (e.g., "open-label", "unblinded", "lost to follow-up").
5. If this chunk contains no methodological details relevant to any domain (e.g., pure references list), return `"domain_evidence": {{}}`.

Domains to look for ({tool_name}):
{domains_summary}

Document chunk {chunk_context}:
{document_text}

Respond with JSON ONLY:
{{
  "domain_evidence": {{
    "D1": [
      {{"quote": "exact verbatim quote from chunk", "page": null, "note": "why relevant"}}
    ]
  }}
}}
"""


DOMAIN_ASSESSMENT_PROMPT = """You are an expert systematic reviewer conducting a rigorous, zero-hallucination Risk of Bias assessment using:
Tool: {tool_name} ({tool_version})
Study Design: {study_design}
Outcome Assessed: {outcome_assessed}
Domain {domain_index} ({domain_short}): {domain_name}

{guidance_block}

STRICT ANTI-HALLUCINATION RULES:
1. Base EVERY answer strictly on the grounded manuscript evidence provided below.
2. Every item in `"evidence"` MUST be an EXACT verbatim quote copied from the manuscript text/excerpts below. If no information is reported in the manuscript for a question, set `"response"` to `"No Information"` (or `"Unclear"` / `"No information"` if that is the tool's allowed option) and put `"No information reported in the manuscript"` in `"evidence"`.
3. Choose `"response"` ONLY from the exact allowed answers listed for each question.
4. Provide clear, transparent `"reasoning"` linking the verbatim quotes to the chosen answer.
5. Also provide `"domain_judgement"` from {allowed_domain_judgements} and `"judgement_rationale"`.{applicability_instruction}

Questions to answer for Domain {domain_index}:
{questions_block}

Grounded Manuscript Evidence (from full line-by-line PDF parse):
{evidence_context}

Respond with JSON ONLY in this exact structure:
{{
  "domain_judgement": "one of {allowed_domain_judgements}",
  "judgement_rationale": "concise domain-level synthesis",
  "applicability_judgement": "Low | High | Unclear | null",
  "answers": {{
    "<question_code>": {{
      "response": "exact allowed answer string",
      "reasoning": "step-by-step justification",
      "evidence": ["verbatim quote 1", "verbatim quote 2"],
      "source_pages": [1]
    }}
  }}
}}
"""

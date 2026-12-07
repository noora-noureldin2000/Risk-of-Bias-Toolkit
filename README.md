# RISK OF BIAS TOOLKIT

**Zero-line-missed PDF parsing, automatic study-design Risk of Bias tool selection, zero-hallucination verbatim quote verification, and publication-grade R `robvis` visualizations.**

Built by combining:
- **Thorough PDF Ingestion & Grounding** (from `DataExtractor_Noora`): Docling + `TesseractOcrOptions` + table structure parsing + `pdf-inspector`/PyMuPDF per-page mapping + 300-DPI scanned-page OCR + figure OCR + heading-aware overlapping chunking so **not a single line** of a study PDF is missed.
- **Structured Framework & Dual-Reviewer Architecture** (from [`rob-luke/risk-of-bias`](https://github.com/rob-luke/risk-of-bias)): Hierarchical `Framework -> Domain -> Question -> ReasonedResponseWithEvidence`, human-in-the-loop review, inter-assessor comparison & agreement plots.
- **Publication-Quality R Diagrams** (from [`mcguinlu/robvis`](https://github.com/mcguinlu/robvis)): Native R `rob_traffic_light()` and `rob_summary()` plots using the fixed project colour code — **green = low risk, yellow = some concerns, red = high risk** — applied automatically to every figure.

---

## Automatic Study Design -> Risk of Bias Tool Picker

Based on [riskofbias.info](https://www.riskofbias.info/), the [Cochrane RoB 2.0 Guidance (2019)](RoB_2.0_guidance_2019.pdf), [Mayo Clinic Critical Appraisal Guide](https://libraryguides.mayo.edu/evidencesynthesis/criticalappraisal), and [OtterSR Risk of Bias Tools Guide](https://www.ottersr.com/guides/risk-of-bias-tools):

| Study Design | Default Tool (`tool_id`) | Alternatives | `robvis` Template |
|---|---|---|---|
| Randomized Controlled Trial (Parallel) | `rob2` (Assignment / ITT) | `rob2_adhering`, `rob1` | `ROB2` |
| Cluster-Randomized Trial | `rob2_cluster` (incl. Domain 1b) | `rob2` | `ROB2-Cluster` |
| Randomized Crossover Trial | `rob2_crossover` (incl. Domain S) | `rob2` | `Generic` |
| Non-Randomized Study of Interventions (NRSI) | `robins_i` (7 domains) | `jbi_quasi_experimental` | `ROBINS-I` |
| Quasi-Experimental / Pre-Post | `jbi_quasi_experimental` | `robins_i` | `Generic` |
| Observational Study of Exposures | `robins_e` (7 domains) | `nos_cohort` | `ROBINS-E` |
| Observational Cohort Study | `nos_cohort` (0-9 stars) | `robins_e`, `robins_i` | `Generic` |
| Observational Case-Control Study | `nos_case_control` (0-9 stars) | `robins_e` | `Generic` |
| Observational Cross-Sectional Study | `nos_cross_sectional` | `jbi_cross_sectional` | `Generic` |
| Diagnostic Test Accuracy (DTA) | `quadas_3` (2026 update) | `quadas_2` | `Generic` / `QUADAS-2` |
| Prognostic Factor Study | `quips` (6 domains) | `nos_cohort` | `QUIPS` |
| Systematic Review / Meta-Analysis | `amstar_2` (16 items, 7 critical) | `robis` | `Generic` |
| Qualitative Research | `jbi_qualitative` (10 items) | - | `Generic` |

---

## Quick Start

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Configure environment (.env)
cp .env.example .env

# 3. Inspect which tool matches your study design
python main.py pick-tool "cluster randomized trial"
python main.py tools

# 4. Assess a single PDF or a folder of PDFs (auto-detects or uses --design)
python main.py assess study.pdf --design "RCT"
python main.py assess ./studies/ --design "diagnostic accuracy" --tool quadas_2

# 5. Launch the Web UI
python main.py web
```

### Generate R `robvis` Diagrams Directly

```bash
python main.py plot output/results/studies_robvis.csv --tool ROB2 --palette cochrane
```

Requires R (`Rscript`) with `ggplot2`, `tidyr`, `scales`, `dplyr`, `stringr`, `magrittr`, and `purrr`. The `mcguinlu/robvis` R plotting engine is vendored in `r_vis/robvis/`.

> The risk-of-bias colour code is fixed in the core plotting logic: **green = low risk**, **yellow = some concerns**, **red = high risk**. The `--palette` option is retained for backwards compatibility, but every named palette is normalised to this code.

---

## Anti-Hallucination & Verification Guarantees

Every quote cited in `evidence` is checked programmatically by `rob_toolkit/extraction/grounding.py` against the full parsed PDF corpus (Docling Markdown + scanned-page OCR + figure OCR) and tagged as:
- `VERIFIED EXACT` — exact match in parsed PDF text (with source page number)
- `VERIFIED FUZZY` — high-similarity match (>= 0.72) across line-breaks/formatting
- `UNVERIFIED QUOTE` — flagged for human reviewer inspection

---

## License

MIT (vendored `robvis` R plotting scripts in `r_vis/robvis/` remain under their MIT license by Luke McGuinness).

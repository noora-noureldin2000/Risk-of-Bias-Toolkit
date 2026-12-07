from __future__ import annotations

import uuid
from html import escape
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse

from config import settings
from rob_toolkit.export import (
    export_framework_as_html,
    export_framework_as_markdown,
    export_robvis_csv,
)
from rob_toolkit.extraction.engine import RoBAssessmentEngine
from rob_toolkit.frameworks.registry import list_frameworks
from rob_toolkit.ingestion.converter import DoclingConverter
from rob_toolkit.r_bridge import generate_robvis_figures
from rob_toolkit.selector import list_supported_designs

APP_WORK_DIR = settings.OUTPUT_DIR / "web_jobs"
APP_WORK_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="RISK OF BIAS TOOLKIT")


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    design_options = ['<option value="auto">Auto-Detect from PDF</option>']
    for rec in list_supported_designs():
        design_options.append(
            f'<option value="{escape(rec.design_key)}">{escape(rec.design_label)} &rarr; {escape(rec.recommended_tool_id)}</option>'
        )

    tool_options = ['<option value="auto">Automatic (Recommended by Design)</option>']
    for item in list_frameworks():
        tool_options.append(
            f'<option value="{escape(item["tool_id"])}">{escape(item["name"])} ({escape(item["tool_id"])})</option>'
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>RISK OF BIAS TOOLKIT</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 min-h-screen py-10 px-4 text-slate-900">
  <div class="max-w-3xl mx-auto bg-white rounded-2xl shadow-sm border border-slate-200 p-8">
    <div class="border-b pb-5 mb-6">
      <p class="text-xs font-bold tracking-widest uppercase text-indigo-600">Evidence Synthesis &amp; Critical Appraisal</p>
      <h1 class="text-3xl font-extrabold mt-1">RISK OF BIAS TOOLKIT</h1>
      <p class="text-sm text-slate-600 mt-2">
        Thorough zero-line-missed PDF parsing (Docling + Tesseract OCR), automatic study-design RoB tool selection,
        grounded verbatim quote verification, and publication-grade R <code>robvis</code> figures.
      </p>
    </div>

    <form action="/analyze" method="post" enctype="multipart/form-data" class="space-y-5"
          onsubmit="document.getElementById('loading').classList.remove('hidden');">
      <div>
        <label class="block text-sm font-semibold mb-1">Upload Study PDF(s)</label>
        <input type="file" name="files" accept="application/pdf" multiple required
               class="block w-full text-sm file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 border border-slate-300 rounded-lg p-2" />
        <p class="text-xs text-slate-500 mt-1">Upload 1 or multiple PDFs to generate combined R robvis summary &amp; traffic-light plots.</p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label class="block text-sm font-semibold mb-1">Study Design</label>
          <select name="design" class="w-full rounded-lg border border-slate-300 p-2 text-sm">
            {''.join(design_options)}
          </select>
        </div>
        <div>
          <label class="block text-sm font-semibold mb-1">RoB Tool (Optional Override)</label>
          <select name="tool" class="w-full rounded-lg border border-slate-300 p-2 text-sm">
            {''.join(tool_options)}
          </select>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <label class="block text-sm font-semibold mb-1">Model Backend</label>
          <select name="backend" class="w-full rounded-lg border border-slate-300 p-2 text-sm">
            <option value="local" {"selected" if settings.VISION_MODE == "local" else ""}>Local (Ollama)</option>
            <option value="cloud" {"selected" if settings.VISION_MODE == "cloud" else ""}>Cloud API</option>
          </select>
        </div>
        <div>
          <label class="block text-sm font-semibold mb-1">Cloud Provider</label>
          <select name="provider" class="w-full rounded-lg border border-slate-300 p-2 text-sm">
            <option value="openai" {"selected" if settings.CLOUD_PROVIDER == "openai" else ""}>OpenAI</option>
            <option value="anthropic" {"selected" if settings.CLOUD_PROVIDER == "anthropic" else ""}>Anthropic Claude</option>
            <option value="gemini" {"selected" if settings.CLOUD_PROVIDER == "gemini" else ""}>Google Gemini</option>
            <option value="muse" {"selected" if settings.CLOUD_PROVIDER == "muse" else ""}>Muse Spark (OpenCode Go)</option>
          </select>
        </div>
        <div>
          <label class="block text-sm font-semibold mb-1">robvis Colour Code</label>
          <p class="w-full rounded-lg border border-slate-200 bg-slate-50 p-2 text-sm text-slate-600">
            <span class="font-semibold text-green-700">Green</span> = low &nbsp;&middot;&nbsp;
            <span class="font-semibold text-yellow-600">Yellow</span> = some concerns &nbsp;&middot;&nbsp;
            <span class="font-semibold text-red-700">Red</span> = high
          </p>
          <input type="hidden" name="palette" value="cochrane" />
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label class="block text-sm font-semibold mb-1">Outcome Assessed (Optional)</label>
          <input type="text" name="outcome" placeholder="e.g. All-cause mortality at 12 months"
                 class="w-full rounded-lg border border-slate-300 p-2 text-sm" />
        </div>
        <div>
          <label class="block text-sm font-semibold mb-1">API Key Override (if Cloud &amp; not in .env)</label>
          <input type="password" name="api_key" placeholder="Optional API key"
                 class="w-full rounded-lg border border-slate-300 p-2 text-sm" />
        </div>
      </div>

      <button type="submit"
              class="w-full py-2.5 px-4 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm shadow-sm transition">
        Parse PDFs &amp; Run Risk of Bias Assessment
      </button>
    </form>

    <div id="loading" class="hidden mt-6 text-center p-4 bg-indigo-50 rounded-lg border border-indigo-200">
      <p class="text-sm font-semibold text-indigo-800">Running full-document PDF ingestion, grounded assessment, and R robvis plotting...</p>
    </div>
  </div>
</body>
</html>"""


@app.post("/analyze", response_class=HTMLResponse)
async def analyze(
    files: List[UploadFile] = File(...),
    design: str = Form("auto"),
    tool: str = Form("auto"),
    outcome: Optional[str] = Form(None),
    backend: str = Form("local"),
    provider: str = Form("openai"),
    palette: str = Form("cochrane"),
    api_key: Optional[str] = Form(None),
) -> str:
    job_id = uuid.uuid4().hex
    job_dir = APP_WORK_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    frameworks = []
    study_links = []
    for f in files:
        fname = Path(f.filename or "study.pdf").name
        pdf_path = job_dir / fname
        pdf_path.write_bytes(await f.read())

        converter = DoclingConverter(pdf_path)
        md_path = Path(converter.convert())
        engine = RoBAssessmentEngine(
            markdown_path=md_path,
            pagemap_path=converter.pagemap_path,
            figure_ocr_path=converter.figure_ocr_path,
            backend=backend,
            provider=provider,
            api_key=api_key or None,
        )
        fw, _ = engine.assess(
            manuscript_name=fname,
            study_design=design,
            tool_id=tool,
            outcome_assessed=outcome or None,
        )
        stem = pdf_path.stem
        fw.save(job_dir / f"{stem}_rob.json")
        export_framework_as_markdown(fw, job_dir / f"{stem}_rob.md")
        export_framework_as_html(fw, job_dir / f"{stem}_rob.html")
        frameworks.append(fw)
        study_links.append((fw, stem))

    csv_path, robvis_tool = export_robvis_csv(frameworks, job_dir / "robvis_summary.csv")
    figs = generate_robvis_figures(
        csv_path=csv_path,
        robvis_tool=robvis_tool,
        outdir=job_dir,
        palette=palette,
    )

    study_cards = []
    for fw, stem in study_links:
        study_cards.append(
            f"<div class='p-4 border rounded-lg bg-white flex flex-wrap items-center justify-between gap-4'>"
            f"<div><p class='font-bold'>{escape(fw.study_label or fw.manuscript or stem)}</p>"
            f"<p class='text-xs text-slate-600'>Tool: {escape(fw.name)} | Overall: <strong>{escape(fw.judgement or 'Pending')}</strong></p></div>"
            f"<div class='text-xs space-x-3'>"
            f"<a class='text-indigo-600 underline' href='/job/{job_id}/{stem}_rob.html' target='_blank'>Interactive Report</a>"
            f"<a class='text-indigo-600 underline' href='/job/{job_id}/{stem}_rob.json'>JSON</a>"
            f"<a class='text-indigo-600 underline' href='/job/{job_id}/{stem}_rob.md'>Markdown</a>"
            f"</div></div>"
        )

    tf_img = (
        f"<div class='mt-6'><h3 class='font-semibold mb-2'>Traffic Light Plot (R robvis)</h3><img src='/job/{job_id}/rob_traffic_light.png' class='max-w-full border rounded-lg' /></div>"
        if figs.get("traffic_light")
        else ""
    )
    summ_img = (
        f"<div class='mt-6'><h3 class='font-semibold mb-2'>Summary Bar Plot (R robvis)</h3><img src='/job/{job_id}/rob_summary.png' class='max-w-full border rounded-lg' /></div>"
        if figs.get("summary")
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Assessment Results</title><script src="https://cdn.tailwindcss.com"></script></head>
<body class="bg-slate-50 py-8 px-4 text-slate-900">
  <div class="max-w-5xl mx-auto space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-bold">Risk of Bias Assessment Results</h1>
      <div class="space-x-3 text-sm">
        <a href="/job/{job_id}/robvis_summary.csv" class="px-3 py-1.5 bg-white border rounded-lg hover:bg-slate-100">Download robvis CSV</a>
        <a href="/" class="px-3 py-1.5 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700">New Assessment</a>
      </div>
    </div>
    <div class="space-y-3">{''.join(study_cards)}</div>
    {tf_img}
    {summ_img}
  </div>
</body>
</html>"""


@app.get("/job/{job_id}/{filename}")
def download_job_file(job_id: str, filename: str) -> FileResponse:
    file_path = APP_WORK_DIR / job_id / Path(filename).name
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)

from html import escape
from pathlib import Path

from rob_toolkit.types import Framework


def export_framework_as_markdown(framework: Framework, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = [f"# {framework.name}"]
    lines.append("")
    if framework.study_label:
        lines.append(f"- **Study:** {framework.study_label}")
    if framework.manuscript:
        lines.append(f"- **Manuscript:** `{framework.manuscript}`")
    if framework.study_design:
        lines.append(f"- **Study Design:** {framework.study_design}")
    if framework.outcome_assessed:
        lines.append(f"- **Outcome Assessed:** {framework.outcome_assessed}")
    if framework.nct_number:
        lines.append(f"- **Registry ID:** {framework.nct_number}")
    if framework.assessor:
        lines.append(f"- **Assessor / Model:** {framework.assessor}")
    if framework.judgement:
        lines.append(f"- **Overall Judgement:** **{framework.judgement}**")
    if framework.metadata.get("ahrq_quality"):
        lines.append(f"- **NOS Quality Grade:** {framework.metadata['ahrq_quality']}")
    if framework.metadata.get("amstar2_confidence"):
        lines.append(f"- **AMSTAR 2 Confidence:** {framework.metadata['amstar2_confidence']}")
    if framework.metadata.get("tool_recommendation_rationale"):
        lines.append(
            f"- **Tool Selection Rationale:** {framework.metadata['tool_recommendation_rationale']}"
        )

    lines.append("\n## Domain Summary\n")
    lines.append("| Domain | Judgement | Applicability |")
    lines.append("|---|---|---|")
    for d in framework.domains:
        app_str = d.applicability_judgement or "-"
        lines.append(f"| {d.short_name}: {d.name} | **{d.judgement or 'Pending'}** | {app_str} |")

    for d in framework.domains:
        lines.append(f"\n## {d.short_name}: {d.name}")
        if d.judgement:
            lines.append(f"**Domain Judgement:** {d.judgement}")
        if d.judgement_rationale:
            lines.append(f"**Rationale:** {d.judgement_rationale}")
        if d.applicability_question:
            lines.append(
                f"**Applicability ({d.applicability_question}):** {d.applicability_judgement or 'Not assessed'}"
            )
        for q in d.questions:
            lines.append(f"\n### {q.question}")
            if q.response is None:
                lines.append("- **Response:** Not answered")
                continue
            lines.append(f"- **Response:** **{q.effective_answer}**")
            if q.response.human_override:
                lines.append(
                    f"- **Human Override Note:** {q.response.human_note or 'Overridden by reviewer'} (AI said: {q.response.response})"
                )
            lines.append(f"- **Reasoning:** {q.response.reasoning}")
            if q.response.verified_evidence:
                lines.append("- **Grounded Evidence (Verified against PDF):**")
                for ve in q.response.verified_evidence:
                    pg = f" (p. {ve.source_page})" if ve.source_page else ""
                    badge = ve.verification_status.upper()
                    lines.append(f"  - `[{badge}]`{pg}: \"{ve.quote}\"")
            elif q.response.evidence:
                lines.append("- **Evidence:**")
                for ev in q.response.evidence:
                    lines.append(f"  - \"{ev}\"")

    path.write_text("\n".join(lines), encoding="utf-8")


def _badge_color(judgement: str | None) -> str:
    low = (judgement or "").lower()
    if low in {"low", "good"}:
        return "bg-emerald-100 text-emerald-800 border-emerald-300"
    if low in {"some concerns", "moderate", "unclear", "fair"}:
        return "bg-amber-100 text-amber-800 border-amber-300"
    if low in {"high", "serious", "poor"}:
        return "bg-red-100 text-red-800 border-red-300"
    if low in {"critical", "very high", "critically low"}:
        return "bg-rose-200 text-rose-950 border-rose-400"
    return "bg-slate-100 text-slate-700 border-slate-300"


def _verify_badge(status: str) -> str:
    if status == "exact":
        return '<span class="px-2 py-0.5 text-xs font-semibold rounded bg-emerald-100 text-emerald-800">VERIFIED EXACT</span>'
    if status == "fuzzy":
        return '<span class="px-2 py-0.5 text-xs font-semibold rounded bg-sky-100 text-sky-800">VERIFIED FUZZY</span>'
    if status == "not_applicable":
        return '<span class="px-2 py-0.5 text-xs font-semibold rounded bg-slate-100 text-slate-700">NO INFO</span>'
    return '<span class="px-2 py-0.5 text-xs font-semibold rounded bg-amber-100 text-amber-900">UNVERIFIED QUOTE</span>'


def export_framework_as_html(framework: Framework, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    domain_rows = []
    for d in framework.domains:
        cls = _badge_color(d.judgement)
        domain_rows.append(
            f"<tr class='border-b'>"
            f"<td class='py-2 px-3 font-medium'>{escape(d.short_name)}: {escape(d.name)}</td>"
            f"<td class='py-2 px-3'><span class='px-2.5 py-0.5 rounded border text-xs font-semibold {cls}'>{escape(d.judgement or 'Pending')}</span></td>"
            f"<td class='py-2 px-3 text-sm text-slate-600'>{escape(d.applicability_judgement or '-')}</td>"
            f"</tr>"
        )

    sections = []
    for d in framework.domains:
        q_cards = []
        for q in d.questions:
            if q.response is None:
                q_cards.append(
                    f"<div class='p-4 bg-slate-50 rounded border'><p class='font-semibold'>{escape(q.question)}</p><p class='text-sm text-slate-500 mt-1'>Not answered</p></div>"
                )
                continue
            ev_items = []
            if q.response.verified_evidence:
                for ve in q.response.verified_evidence:
                    pg = f" <span class='text-xs text-slate-500'>(p. {ve.source_page})</span>" if ve.source_page else ""
                    ev_items.append(
                        f"<li class='text-sm text-slate-700'>{_verify_badge(ve.verification_status)}{pg} &ldquo;{escape(ve.quote)}&rdquo;</li>"
                    )
            else:
                for ev in q.response.evidence:
                    ev_items.append(f"<li class='text-sm text-slate-700'>&ldquo;{escape(ev)}&rdquo;</li>")

            q_cards.append(
                f"<div class='p-4 bg-white rounded-lg border border-slate-200 space-y-2'>"
                f"<div class='flex items-start justify-between gap-4'>"
                f"<p class='font-semibold text-slate-900'>{escape(q.question)}</p>"
                f"<span class='shrink-0 px-2.5 py-0.5 rounded bg-indigo-50 text-indigo-800 border border-indigo-200 text-xs font-semibold'>{escape(q.effective_answer or '')}</span>"
                f"</div>"
                f"<p class='text-sm text-slate-700'><strong>Reasoning:</strong> {escape(q.response.reasoning)}</p>"
                f"<ul class='space-y-1 list-none pl-0'>{''.join(ev_items)}</ul>"
                f"</div>"
            )

        d_cls = _badge_color(d.judgement)
        sections.append(
            f"<section class='mt-8 space-y-3'>"
            f"<div class='flex items-center justify-between border-b pb-2'>"
            f"<h2 class='text-xl font-bold text-slate-900'>{escape(d.short_name)}: {escape(d.name)}</h2>"
            f"<span class='px-3 py-1 rounded border text-sm font-semibold {d_cls}'>{escape(d.judgement or 'Pending')}</span>"
            f"</div>"
            f"{f'<p class=\"text-sm text-slate-600\">{escape(d.judgement_rationale)}</p>' if d.judgement_rationale else ''}"
            f"<div class='space-y-3'>{''.join(q_cards)}</div>"
            f"</section>"
        )

    overall_cls = _badge_color(framework.judgement)
    extra_badges = ""
    if framework.metadata.get("ahrq_quality"):
        extra_badges += f"<span class='ml-2 px-2.5 py-1 rounded bg-slate-100 text-slate-800 text-xs font-medium'>{escape(str(framework.metadata['ahrq_quality']))}</span>"
    if framework.metadata.get("amstar2_confidence"):
        extra_badges += f"<span class='ml-2 px-2.5 py-1 rounded bg-slate-100 text-slate-800 text-xs font-medium'>Confidence: {escape(str(framework.metadata['amstar2_confidence']))}</span>"

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{escape(framework.name)} — {escape(framework.study_label or '')}</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-900 py-8 px-4">
  <div class="max-w-5xl mx-auto bg-white shadow-sm rounded-xl border border-slate-200 p-8">
    <div class="flex flex-wrap items-center justify-between gap-4 border-b pb-6">
      <div>
        <p class="text-xs uppercase tracking-wider text-indigo-600 font-semibold">RISK OF BIAS TOOLKIT</p>
        <h1 class="text-2xl font-bold mt-1">{escape(framework.name)}</h1>
        <p class="text-sm text-slate-600 mt-1">Study: <strong>{escape(framework.study_label or framework.manuscript or '')}</strong> &bull; Design: {escape(framework.study_design)}</p>
        <p class="text-xs text-slate-500 mt-0.5">Outcome: {escape(framework.outcome_assessed or 'Primary outcome')}{f' &bull; Registry: {escape(framework.nct_number)}' if framework.nct_number else ''}</p>
      </div>
      <div class="text-right">
        <span class="px-3.5 py-1.5 rounded-lg border text-sm font-bold {overall_cls}">Overall: {escape(framework.judgement or 'Pending')}</span>
        {extra_badges}
      </div>
    </div>

    <div class="mt-6">
      <h2 class="text-lg font-semibold mb-2">Domain Judgements</h2>
      <table class="w-full text-left border-collapse text-sm">
        <thead><tr class="bg-slate-100 border-b"><th class="py-2 px-3">Domain</th><th class="py-2 px-3">Judgement</th><th class="py-2 px-3">Applicability</th></tr></thead>
        <tbody>{''.join(domain_rows)}</tbody>
      </table>
    </div>

    {''.join(sections)}
  </div>
</body>
</html>"""
    path.write_text(html_doc, encoding="utf-8")

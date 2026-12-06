from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Mapping

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.figure import Figure
from rich.console import Console
from rich.table import Table

from rob_toolkit.types import Framework


def load_frameworks_from_directory(directory: Path | str) -> List[Framework]:
    path = Path(directory)
    frameworks: list[Framework] = []
    for json_file in sorted(path.glob("*.json")):
        if json_file.name.endswith("_pagemap.json") or json_file.name.endswith("_figure_ocr.json"):
            continue
        try:
            frameworks.append(Framework.load(json_file))
        except Exception:
            continue
    return frameworks


def summarise_frameworks(
    frameworks: List[Framework],
) -> Dict[str, Dict[str, str | None]]:
    summary: dict[str, dict[str, str | None]] = {}
    for fw in frameworks:
        label = fw.study_label or fw.manuscript or "Study"
        domain_results: dict[str, str | None] = {}
        for domain in fw.domains:
            if not domain.is_overall:
                domain_results[domain.short_name or domain.name] = domain.judgement
        domain_results["Overall"] = fw.judgement
        summary[label] = domain_results
    return summary


def print_summary(
    summary: Mapping[str, Mapping[str, str | None]],
    console: Console | None = None,
) -> None:
    if console is None:
        console = Console()
    if not summary:
        console.print("No summaries to display.")
        return

    domain_names = list(next(iter(summary.values())).keys())
    table = Table(show_header=True, header_style="bold")
    table.add_column("Study")
    for d in domain_names:
        table.add_column(d, justify="center")

    symbols = {
        "low": "+",
        "good": "+",
        "some concerns": "-",
        "moderate": "-",
        "unclear": "?",
        "fair": "-",
        "high": "x",
        "serious": "x",
        "poor": "x",
        "critical": "!",
        "very high": "!",
    }

    for study, domains in summary.items():
        row = [study]
        for d in domain_names:
            j = domains.get(d)
            sym = symbols.get((j or "").lower(), "?")
            row.append(f"{sym} ({j})" if j else "?")
        table.add_row(*row)
    console.print(table)


def compare_frameworks(fw1: Framework, fw2: Framework) -> pd.DataFrame:
    assessor1 = fw1.assessor or "assessor_1"
    assessor2 = fw2.assessor or "assessor_2"
    if assessor1 == assessor2:
        assessor1 = f"{assessor1}_1"
        assessor2 = f"{assessor2}_2"

    if len(fw1.domains) != len(fw2.domains):
        raise ValueError("Frameworks have different numbers of domains")

    rows: list[dict[str, str | bool | None]] = []
    for d1, d2 in zip(fw1.domains, fw2.domains):
        if len(d1.questions) != len(d2.questions):
            raise ValueError(f"Domain {d1.name} has different numbers of questions")
        for q1, q2 in zip(d1.questions, d2.questions):
            a1 = q1.effective_answer
            a2 = q2.effective_answer
            rows.append(
                {
                    "domain_short": d1.short_name or f"D{d1.index}",
                    "question_short": q1.code or f"Q{q1.index}",
                    "domain": d1.name,
                    "question": q1.question,
                    assessor1: a1,
                    assessor2: a2,
                    "agreement": a1 == a2,
                }
            )
    return pd.DataFrame(rows)


def plot_assessor_agreement(df: pd.DataFrame) -> Figure:
    required_cols = {"domain_short", "question_short", "domain", "question", "agreement"}
    if not required_cols.issubset(df.columns):
        raise ValueError("DataFrame must come from compare_frameworks()")
    assessor_cols = [c for c in df.columns if c not in required_cols]
    if len(assessor_cols) != 2:
        raise ValueError("Expected exactly two assessor columns")
    a1, a2 = assessor_cols

    all_vals = list(dict.fromkeys([v for v in list(df[a1]) + list(df[a2]) if v is not None]))
    if any(v is None for v in list(df[a1]) + list(df[a2])):
        all_vals.append("Unanswered")
    cat_map = {c: i for i, c in enumerate(all_vals)}
    cat_map[None] = cat_map.get("Unanswered", len(all_vals))

    fig, ax = plt.subplots(figsize=(max(10, len(df) * 0.55), 4.5))
    for i, (_, row) in enumerate(df.iterrows()):
        y1 = cat_map[row[a1]]
        y2 = cat_map[row[a2]]
        colour = "black" if row["agreement"] else "red"
        ax.scatter(i, y1, marker="x", color=colour)
        ax.scatter(i, y2, marker="o", facecolors="none", edgecolors=colour)
        if not row["agreement"]:
            ax.plot([i, i], [y1, y2], color="red", linewidth=1, alpha=0.7)

    ax.set_xticks(range(len(df)))
    ax.set_xticklabels(df["question_short"], rotation=45, ha="right")
    ax.set_yticks(range(len(all_vals)))
    ax.set_yticklabels(all_vals)
    pct = df["agreement"].mean() * 100
    ax.set_title(f"Inter-Assessor Agreement: {pct:.1f}%")
    fig.tight_layout()
    return fig

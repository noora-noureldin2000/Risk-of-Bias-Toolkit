import csv
from pathlib import Path
from typing import Sequence

from rob_toolkit.types import Framework


def map_judgement_for_robvis(judgement: str | None, robvis_tool: str) -> str:
    """Normalize domain/overall judgement labels to what mcguinlu/robvis expects."""
    if not judgement:
        return "No information"
    low = judgement.strip().lower()

    if robvis_tool in {"ROB2", "ROB2-Cluster", "QUADAS-2"}:
        mapping = {
            "low": "Low",
            "some concerns": "Some concerns",
            "moderate": "Some concerns",
            "unclear": "Some concerns",
            "insufficient information": "No information",
            "high": "High",
            "critical": "High",
            "no information": "No information",
            "not applicable": "Not applicable",
        }
        return mapping.get(low, "Some concerns")

    if robvis_tool == "ROBINS-I":
        mapping = {
            "low": "Low",
            "moderate": "Moderate",
            "some concerns": "Moderate",
            "serious": "Serious",
            "high": "Serious",
            "critical": "Critical",
            "very high": "Critical",
            "no information": "No information",
            "not applicable": "Not applicable",
        }
        return mapping.get(low, "No information")

    if robvis_tool == "ROBINS-E":
        mapping = {
            "low": "Low",
            "some concerns": "Some concerns",
            "moderate": "Some concerns",
            "high": "High",
            "serious": "High",
            "very high": "Very high",
            "critical": "Very high",
            "no information": "No information",
            "not applicable": "Not applicable",
        }
        return mapping.get(low, "No information")

    if robvis_tool == "QUIPS":
        mapping = {
            "low": "Low",
            "moderate": "Moderate",
            "some concerns": "Moderate",
            "high": "High",
            "no information": "No information",
            "not applicable": "Not applicable",
        }
        return mapping.get(low, "Moderate")

    # Generic / ROB1
    mapping = {
        "low": "Low",
        "good": "Low",
        "some concerns": "Some concerns",
        "moderate": "Some concerns",
        "unclear": "Unclear",
        "fair": "Some concerns",
        "insufficient information": "No information",
        "high": "High",
        "serious": "High",
        "poor": "High",
        "critical": "Critical",
        "very high": "Critical",
        "no information": "No information",
        "not applicable": "Low",
    }
    return mapping.get(low, judgement)


def export_robvis_csv(
    frameworks: Sequence[Framework],
    out_path: Path | str,
    include_weight: bool = True,
) -> tuple[Path, str]:
    """Export one or more completed frameworks into a robvis-compatible CSV.

    Returns ``(csv_path, robvis_tool_name)``.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not frameworks:
        out_path.write_text("", encoding="utf-8")
        return out_path, "ROB2"

    first = frameworks[0]
    robvis_tool = first.robvis_tool or "Generic"
    # If mixed tools in batch, fall back to Generic
    if any((fw.robvis_tool or "Generic") != robvis_tool for fw in frameworks):
        robvis_tool = "Generic"

    domains = [d for d in first.domains if not d.is_overall]
    if robvis_tool == "ROB2-Cluster":
        domain_headers = ["D1", "D1b", "D2", "D3", "D4", "D5"]
    elif robvis_tool in {"ROB2", "ROBINS-I", "ROBINS-E", "QUADAS-2", "QUIPS"}:
        domain_headers = [f"D{i}" for i in range(1, len(domains) + 1)]
    else:
        # Generic/ROB1: use clean domain names (no dots)
        domain_headers = [d.name.replace(".", " ").strip() for d in domains]

    headers = ["Study"] + domain_headers + ["Overall"]
    if include_weight:
        headers.append("Weight")

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for idx, fw in enumerate(frameworks, start=1):
            label = (fw.study_label or fw.manuscript or f"Record {idx}").strip()
            if label.lower() in {"study", "overall", "weight"}:
                label = f"{label}_{idx}"
            fw_domains = [d for d in fw.domains if not d.is_overall]
            row = [label]
            for d in fw_domains[: len(domain_headers)]:
                row.append(map_judgement_for_robvis(d.judgement, robvis_tool))
            while len(row) < 1 + len(domain_headers):
                row.append("No information")
            row.append(map_judgement_for_robvis(fw.judgement, robvis_tool))
            if include_weight:
                row.append(str(fw.weight if fw.weight is not None else 1.0))
            writer.writerow(row)

    return out_path, robvis_tool

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from config import settings
from rob_toolkit.export import (
    compare_frameworks,
    export_framework_as_html,
    export_framework_as_markdown,
    export_robvis_csv,
    load_frameworks_from_directory,
    plot_assessor_agreement,
    print_summary,
    summarise_frameworks,
)
from rob_toolkit.extraction.engine import RoBAssessmentEngine
from rob_toolkit.frameworks.registry import list_frameworks
from rob_toolkit.human import run_human_framework
from rob_toolkit.ingestion.converter import DoclingConverter
from rob_toolkit.r_bridge import generate_robvis_figures
from rob_toolkit.selector import list_supported_designs, pick_tool_for_design
from rob_toolkit.types import Framework
from rob_toolkit.utils.helpers import logger

app = typer.Typer(
    help="RISK OF BIAS TOOLKIT — Thorough PDF parsing, automatic tool selection, grounded assessment, and R robvis figures.",
    pretty_exceptions_enable=False,
)
console = Console()


@app.command("pick-tool")
def pick_tool(
    design: str = typer.Argument(..., help="Study design (e.g. 'RCT', 'cluster RCT', 'cohort', 'case-control', 'diagnostic accuracy', 'non-randomized intervention')"),
    tool: str = typer.Option("auto", help="Optional explicit tool override"),
) -> None:
    """Automatically pick the right Risk of Bias tool for a given study design."""
    rec, fw = pick_tool_for_design(design, prefer_tool=tool)
    console.print(f"\n[bold cyan]Study Design:[/bold cyan] {rec.design_label}")
    console.print(f"[bold green]Recommended Tool:[/bold green] {fw.name} ([bold]{fw.tool_id}[/bold])")
    console.print(f"[bold]robvis Template:[/bold] {fw.robvis_tool}")
    console.print(f"[bold]Domains ({len(fw.domains)}):[/bold] " + ", ".join(f"{d.short_name}: {d.name}" for d in fw.domains))
    if rec.alternative_tool_ids:
        console.print(f"[bold]Alternatives:[/bold] {', '.join(rec.alternative_tool_ids)}")
    console.print(f"[bold]Rationale:[/bold] {rec.rationale}")
    console.print(f"[dim]Basis: {rec.source_basis}[/dim]\n")


@app.command()
def tools() -> None:
    """List all supported study designs and Risk of Bias / Critical Appraisal tools."""
    d_table = Table(title="Study Design -> Automatic Tool Picker", show_header=True)
    d_table.add_column("Design Key", style="cyan")
    d_table.add_column("Study Design")
    d_table.add_column("Recommended Tool", style="green")
    d_table.add_column("Alternatives")
    for rec in list_supported_designs():
        d_table.add_row(
            rec.design_key,
            rec.design_label,
            rec.recommended_tool_id,
            ", ".join(rec.alternative_tool_ids) or "-",
        )
    console.print(d_table)

    f_table = Table(title="All Available Appraisal Frameworks", show_header=True)
    f_table.add_column("Tool ID", style="cyan")
    f_table.add_column("Name")
    f_table.add_column("robvis", style="magenta")
    f_table.add_column("Domains", justify="right")
    f_table.add_column("Items", justify="right")
    for item in list_frameworks():
        f_table.add_row(
            item["tool_id"],
            item["name"],
            item["robvis_tool"],
            item["domains"],
            item["questions"],
        )
    console.print(f_table)


@app.command()
def assess(
    manuscript: str = typer.Argument(..., help="Path to a PDF file or a directory of PDFs"),
    design: str = typer.Option("auto", "--design", "-d", help="Study design (e.g. 'RCT', 'cohort', 'diagnostic accuracy', or 'auto')"),
    tool: str = typer.Option("auto", "--tool", "-t", help="Explicit tool ID override (e.g. rob2, robins_i, robins_e, nos_cohort, quadas_2, quadas_3)"),
    outcome: Optional[str] = typer.Option(None, "--outcome", "-o", help="Specific outcome being assessed"),
    mode: Optional[str] = typer.Option(None, "--mode", help="Model mode: local or cloud"),
    provider: Optional[str] = typer.Option(None, "--provider", help="Cloud provider: openai, anthropic, gemini, or muse"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Explicit model name"),
    guidance_document: Optional[str] = typer.Option(None, "--guidance-document", "-g", help="Optional PDF/txt guidance document"),
    skip_ingestion: bool = typer.Option(False, "--skip-ingestion", help="Reuse cached Docling Markdown + pagemap"),
    chunk_size: int = typer.Option(30000, "--chunk-size", help="Max characters per chunk for zero-line-missed scanning"),
    chunk_overlap: int = typer.Option(2000, "--chunk-overlap", help="Character overlap between chunks"),
    palette: str = typer.Option("cochrane", "--palette", help="robvis palette; the standard green=low / yellow=some concerns / red=high code is enforced (legacy 'colourblind' is accepted as an alias)"),
    weighted: bool = typer.Option(False, "--weighted", help="Weight summary barplot by study weights"),
    no_r_plots: bool = typer.Option(False, "--no-r-plots", help="Skip R robvis figure generation"),
    force: bool = typer.Option(False, "--force", help="Reprocess even if cached JSON result exists"),
) -> None:
    """Ingest PDF(s) thoroughly, pick RoB tool, run zero-hallucination assessment, and generate R robvis figures."""
    target = Path(manuscript)
    if not target.exists():
        console.print(f"[red]Path not found:[/red] {target}")
        raise typer.Exit(1)

    pdfs = sorted(p for p in target.iterdir() if p.is_file() and p.suffix.lower() == ".pdf") if target.is_dir() else [target]
    if not pdfs:
        console.print(f"[red]No PDF files found at:[/red] {target}")
        raise typer.Exit(1)

    completed: list[Framework] = []
    guidance_path = Path(guidance_document) if guidance_document else None

    for pdf_path in pdfs:
        json_out = settings.RESULTS_DIR / f"{pdf_path.stem}_rob.json"
        md_out = settings.RESULTS_DIR / f"{pdf_path.stem}_rob.md"
        html_out = settings.RESULTS_DIR / f"{pdf_path.stem}_rob.html"

        if json_out.exists() and not force:
            console.print(f"[cyan]Loading cached assessment:[/cyan] {json_out}")
            fw = Framework.load(json_out)
        else:
            if skip_ingestion:
                md_path = settings.MARKDOWN_DIR / pdf_path.stem / f"{pdf_path.stem}.md"
                if not md_path.exists():
                    console.print(f"[red]--skip-ingestion set but markdown missing:[/red] {md_path}")
                    raise typer.Exit(1)
                pm = md_path.parent / f"{pdf_path.stem}_pagemap.json"
                fo = settings.IMAGES_DIR / pdf_path.stem / f"{pdf_path.stem}_figure_ocr.json"
                pagemap_path = pm if pm.exists() else None
                figure_ocr_path = fo if fo.exists() else None
            else:
                converter = DoclingConverter(pdf_path)
                md_path = Path(converter.convert())
                pagemap_path = converter.pagemap_path
                figure_ocr_path = converter.figure_ocr_path

            engine = RoBAssessmentEngine(
                markdown_path=md_path,
                pagemap_path=pagemap_path,
                figure_ocr_path=figure_ocr_path,
                backend=mode,
                provider=provider,
                model_name=model,
            )
            fw, rec = engine.assess(
                manuscript_name=pdf_path.name,
                study_design=design,
                tool_id=tool,
                outcome_assessed=outcome,
                guidance_document=guidance_path,
                chunk_chars=chunk_size,
                chunk_overlap=chunk_overlap,
            )
            fw.save(json_out)

        export_framework_as_markdown(fw, md_out)
        export_framework_as_html(fw, html_out)
        completed.append(fw)
        console.print(
            f"[green]Completed:[/green] {pdf_path.name} | Tool: [bold]{fw.tool_id}[/bold] | Overall: [bold]{fw.judgement}[/bold]"
        )

    summary_map = summarise_frameworks(completed)
    print_summary(summary_map, console=console)

    batch_stem = target.stem if target.is_file() else target.name or "batch"
    csv_path, robvis_tool = export_robvis_csv(
        completed, settings.RESULTS_DIR / f"{batch_stem}_robvis.csv"
    )
    console.print(f"[cyan]robvis CSV saved:[/cyan] {csv_path} (template={robvis_tool})")

    if not no_r_plots:
        plots_outdir = settings.PLOTS_DIR / batch_stem
        figs = generate_robvis_figures(
            csv_path=csv_path,
            robvis_tool=robvis_tool,
            outdir=plots_outdir,
            palette=palette,
            weighted=weighted,
        )
        if figs.get("traffic_light"):
            console.print(f"[green]R Traffic Light Plot:[/green] {figs['traffic_light']}")
        if figs.get("summary"):
            console.print(f"[green]R Summary Plot:[/green] {figs['summary']}")


@app.command()
def human(
    manuscript: str = typer.Argument(..., help="Path to PDF manuscript"),
    design: str = typer.Option("RCT", "--design", "-d", help="Study design"),
    tool: str = typer.Option("auto", "--tool", "-t", help="Explicit tool ID override"),
    force: bool = typer.Option(False, "--force", help="Force new entry even if human JSON exists"),
) -> None:
    """Interactively enter or override Risk of Bias judgments in the terminal."""
    pdf_path = Path(manuscript)
    out_json = settings.RESULTS_DIR / f"{pdf_path.stem}_human_rob.json"
    if out_json.exists() and not force:
        fw = Framework.load(out_json)
    else:
        _, fw = pick_tool_for_design(design, prefer_tool=tool)
        fw = run_human_framework(pdf_path, fw)
        fw.save(out_json)
    export_framework_as_markdown(fw, settings.RESULTS_DIR / f"{pdf_path.stem}_human_rob.md")
    export_framework_as_html(fw, settings.RESULTS_DIR / f"{pdf_path.stem}_human_rob.html")
    console.print(f"[green]Saved human assessment:[/green] {out_json}")


@app.command()
def compare(
    assessment1: str = typer.Argument(..., help="Path to first JSON assessment"),
    assessment2: str = typer.Argument(..., help="Path to second JSON assessment"),
    output: str = typer.Option("comparison_plot.png", "--output", "-o", help="Agreement plot PNG path"),
) -> None:
    """Compare two Risk of Bias assessments (e.g. AI vs Human) and plot agreement."""
    fw1 = Framework.load(Path(assessment1))
    fw2 = Framework.load(Path(assessment2))
    df = compare_frameworks(fw1, fw2)
    pct = df["agreement"].mean() * 100
    console.print(f"\n[bold]Inter-Assessor Agreement:[/bold] {pct:.1f}%")
    fig = plot_assessor_agreement(df)
    out_path = Path(output)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    console.print(f"[green]Agreement plot saved:[/green] {out_path}")


@app.command()
def plot(
    input_path: str = typer.Argument(..., help="Path to robvis CSV or directory of *_rob.json files"),
    tool: Optional[str] = typer.Option(None, "--tool", "-t", help="robvis tool template (ROB2, ROB2-Cluster, ROBINS-I, ROBINS-E, QUADAS-2, QUIPS, Generic)"),
    outdir: str = typer.Option(str(settings.PLOTS_DIR), "--outdir", "-o", help="Directory for generated R figures"),
    palette: str = typer.Option("cochrane", "--palette", help="robvis palette; the standard green=low / yellow=some concerns / red=high code is enforced (legacy 'colourblind' is accepted as an alias)"),
    weighted: bool = typer.Option(False, "--weighted", help="Use Weight column for summary plot"),
    no_overall: bool = typer.Option(False, "--no-overall", help="Exclude Overall column from plots"),
    fmt: str = typer.Option("png", "--format", help="Output format: png, jpeg, tiff, eps, pdf"),
) -> None:
    """Generate publication-quality R robvis traffic light and summary plots."""
    p = Path(input_path)
    if p.is_dir():
        fws = load_frameworks_from_directory(p)
        if not fws:
            console.print(f"[red]No valid assessment JSONs in {p}[/red]")
            raise typer.Exit(1)
        csv_path, detected_tool = export_robvis_csv(fws, Path(outdir) / "robvis_summary.csv")
        robvis_tool = tool or detected_tool
    else:
        csv_path = p
        robvis_tool = tool or "ROB2"

    figs = generate_robvis_figures(
        csv_path=csv_path,
        robvis_tool=robvis_tool,
        outdir=Path(outdir),
        palette=palette,
        weighted=weighted,
        overall=not no_overall,
        fmt=fmt,
    )
    console.print(f"Traffic Light Plot: {figs.get('traffic_light')}")
    console.print(f"Summary Plot: {figs.get('summary')}")


@app.command()
def web(
    host: str = typer.Option("127.0.0.1", help="Host address"),
    port: int = typer.Option(8000, help="Port number"),
    reload: bool = typer.Option(False, "--reload/--no-reload", help="Auto-reload"),
) -> None:
    """Launch the RISK OF BIAS TOOLKIT web interface."""
    import uvicorn

    uvicorn.run("rob_toolkit.web:app", host=host, port=port, reload=reload)

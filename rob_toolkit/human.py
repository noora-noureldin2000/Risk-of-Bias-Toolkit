from pathlib import Path

from rich.console import Console
from rich.prompt import Prompt

from rob_toolkit.types import Framework, ReasonedResponseWithEvidence


def run_human_framework(
    manuscript_path: Path,
    framework: Framework,
) -> Framework:
    """Interactive terminal workflow for human Risk of Bias entry or override."""
    console = Console()
    framework.manuscript = manuscript_path.name
    framework.study_label = framework.study_label or manuscript_path.stem
    framework.assessor = Prompt.ask("Assessor name/initials", default="Human_Reviewer")

    for domain in framework.domains:
        console.rule(f"Domain {domain.index}: {domain.name}")
        for q in domain.questions:
            console.print(f"\n[bold]{q.question}[/bold]")
            if q.guidance:
                console.print(f"[dim]Guidance: {q.guidance}[/dim]")
            if q.response:
                console.print(
                    f"[cyan]Current AI response:[/cyan] {q.response.response} | Reasoning: {q.response.reasoning}"
                )
            default_choice = (
                q.response.response
                if q.response
                else (q.allowed_answers[0] if q.allowed_answers else "")
            )
            if q.allowed_answers:
                for idx, opt in enumerate(q.allowed_answers, start=1):
                    console.print(f"  [{idx}] {opt}")
                raw = Prompt.ask(
                    "Select option number or exact label (Enter to keep default)",
                    default=default_choice,
                )
                if raw.isdigit() and 1 <= int(raw) <= len(q.allowed_answers):
                    chosen = q.allowed_answers[int(raw) - 1]
                else:
                    chosen = raw
            else:
                chosen = Prompt.ask("Response", default=default_choice)

            note = Prompt.ask("Reasoning / supporting note", default="")
            if q.response is not None:
                if chosen != q.response.response:
                    q.response.human_override = chosen
                    q.response.human_note = note or "Human override"
            else:
                q.response = ReasonedResponseWithEvidence(
                    response=chosen,
                    reasoning=note or "Human assessment",
                    evidence=[],
                )

    console.rule("Assessment Complete")
    console.print(f"[bold green]Overall Judgement:[/bold green] {framework.judgement}")
    return framework

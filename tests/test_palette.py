from pathlib import Path

import rob_toolkit.r_bridge as r_bridge
from rob_toolkit.export.colours import (
    HIGH_COLOUR,
    LOW_COLOUR,
    SOME_CONCERNS_COLOUR,
    STANDARD_PALETTE,
    normalize_palette,
)


def test_standard_colour_values() -> None:
    """Low = green, some concerns = yellow, high = red."""
    assert LOW_COLOUR == "#02C100"
    assert SOME_CONCERNS_COLOUR == "#E2DF07"
    assert HIGH_COLOUR == "#BF0000"
    assert STANDARD_PALETTE == "cochrane"


def test_all_palette_names_normalise_to_standard() -> None:
    for requested in ("cochrane", "colourblind", "colorblind", "COCHRANE", "", None):
        assert normalize_palette(requested) == STANDARD_PALETTE


def test_r_bridge_forces_standard_palette(monkeypatch, tmp_path: Path) -> None:
    captured: dict[str, list[str]] = {}

    class _Completed:
        returncode = 0
        stderr = ""

    def _fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        return _Completed()

    monkeypatch.setattr(r_bridge, "find_rscript", lambda: "Rscript")
    monkeypatch.setattr(r_bridge.subprocess, "run", _fake_run)

    r_bridge.generate_robvis_figures(
        csv_path=tmp_path / "robvis.csv",
        robvis_tool="ROB2",
        outdir=tmp_path / "plots",
        palette="colourblind",
    )

    cmd = captured["cmd"]
    assert cmd[cmd.index("--palette") + 1] == "cochrane"


def test_r_engine_contains_standard_hex_values() -> None:
    helpers = (
        Path(__file__).resolve().parent.parent / "r_vis" / "robvis" / "helpers.R"
    ).read_text(encoding="utf-8")
    for hex_value in (LOW_COLOUR, SOME_CONCERNS_COLOUR, HIGH_COLOUR):
        assert hex_value in helpers

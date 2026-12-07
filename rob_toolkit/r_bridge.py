import shutil
import subprocess
from pathlib import Path
from typing import Optional

from config import settings
from rob_toolkit.export.colours import normalize_palette
from rob_toolkit.utils.helpers import logger


def find_rscript() -> Optional[str]:
    configured = settings.RSCRIPT_CMD
    found = shutil.which(configured)
    if found:
        return found
    # Common Windows R installation fallback
    r_base = Path("C:/Program Files/R")
    if r_base.exists():
        candidates = sorted(r_base.glob("R-*/bin/Rscript.exe"), reverse=True)
        if candidates:
            return str(candidates[0])
    return None


def generate_robvis_figures(
    csv_path: Path | str,
    robvis_tool: str,
    outdir: Path | str,
    palette: str = "cochrane",
    weighted: bool = False,
    overall: bool = True,
    psize: int = 10,
    dpi: int = 600,
    fmt: str = "png",
) -> dict[str, Optional[Path]]:
    """Invoke Rscript + mcguinlu/robvis to generate traffic light & summary figures."""
    csv_path = Path(csv_path)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    # Enforce the project-wide semantic colour code (green = low,
    # yellow = some concerns, red = high) for every figure.
    palette = normalize_palette(palette)

    rscript = find_rscript()
    if not rscript:
        logger.warning("Rscript not found; skipping R robvis figure generation.")
        return {"traffic_light": None, "summary": None}

    script_path = settings.BASE_DIR / "r_vis" / "generate_plots.R"
    robvis_dir = settings.BASE_DIR / "r_vis" / "robvis"
    if not script_path.exists():
        logger.warning(f"R plotting script missing: {script_path}")
        return {"traffic_light": None, "summary": None}

    cmd = [
        rscript,
        str(script_path),
        "--csv",
        str(csv_path),
        "--tool",
        robvis_tool,
        "--outdir",
        str(outdir),
        "--palette",
        palette,
        "--psize",
        str(psize),
        "--dpi",
        str(dpi),
        "--format",
        fmt,
        "--robvis-dir",
        str(robvis_dir),
    ]
    if weighted:
        cmd.append("--weighted")
    if not overall:
        cmd.append("--no-overall")

    logger.info(f"Running R robvis visualization: {' '.join(cmd)}")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        logger.warning(
            f"R robvis generation returned code {proc.returncode}:\n{proc.stderr}"
        )
        return {"traffic_light": None, "summary": None}

    tf_file = outdir / f"rob_traffic_light.{fmt}"
    summ_file = outdir / f"rob_summary.{fmt}"
    return {
        "traffic_light": tf_file if tf_file.exists() else None,
        "summary": summ_file if summ_file.exists() else None,
    }

"""Project-wide Risk of Bias colour code.

The toolkit fixes the semantic colours used in every generated figure so
that a given judgement always has the same meaning and appearance:

    Low             -> green
    Some concerns   -> yellow
    High            -> red
    Critical        -> dark red
    No information  -> blue
    Not applicable  -> grey

The canonical palette name is ``cochrane``.  ``normalize_palette`` maps any
other requested palette (including the legacy ``colourblind`` option) back to
this standard so that the colour code cannot drift between the CLI, the web
app and library calls.
"""

from __future__ import annotations

from rob_toolkit.utils.helpers import logger

#: Standard risk-of-bias colours (used by the vendored robvis R engine).
LOW_COLOUR = "#02C100"
SOME_CONCERNS_COLOUR = "#E2DF07"
HIGH_COLOUR = "#BF0000"
CRITICAL_COLOUR = "#820000"
NO_INFORMATION_COLOUR = "#4EA1F7"
NOT_APPLICABLE_COLOUR = "#CCCCCC"

#: Green = low, yellow = some concerns, red = high.
STANDARD_PALETTE = "cochrane"

#: Human-readable label used by the CLI and web interface.
STANDARD_PALETTE_LABEL = "Standard (green = low, yellow = some concerns, red = high)"

#: Legacy names that are still accepted for backwards compatibility.
PALETTE_ALIASES = {
    "cochrane": STANDARD_PALETTE,
    "colourblind": STANDARD_PALETTE,
    "colorblind": STANDARD_PALETTE,
}


def normalize_palette(palette: str | None) -> str:
    """Return the canonical palette name.

    The semantic colour code is mandatory, so every recognised alias resolves
    to :data:`STANDARD_PALETTE`.  An unknown value is also normalised (with a
    warning) rather than being allowed to produce a non-standard figure.
    """
    key = (palette or STANDARD_PALETTE).strip().lower()
    canonical = PALETTE_ALIASES.get(key)
    if canonical is None:
        logger.warning(
            "Unknown robvis palette %r; using the standard green/yellow/red colour code instead.",
            palette,
        )
        return STANDARD_PALETTE
    if key != STANDARD_PALETTE:
        logger.info(
            "Palette %r is mapped to the standard green/yellow/red colour code.",
            palette,
        )
    return canonical

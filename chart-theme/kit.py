"""Chart style for the figures, usable from any Python script or notebook.

    import sys; sys.path.insert(0, "chart-theme")
    import kit
    kit.use("light")      # or "dark"
    fig, ax = plt.subplots()

`use` registers the bundled Inter (labels, ticks, legends; Latin, Russian and Kazakh Cyrillic) and
Plus Jakarta Sans Bold (titles) so figures match the web pages, then applies the style sheet.
Plus Jakarta Sans has no Cyrillic: TITLE_FONT lists Inter after it, so a Cyrillic title falls back to Inter.
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent

# Same order as palette.css: ink, plum, moss. Assign in this order; past three series fold into "Other".
SERIES = {
    "light": ["#262626", "#934a8b", "#5f7d32"],
    "dark": ["#e4e4e7", "#b26fa9", "#86a054"],
}
INK_3 = {"light": "#6b6b6b", "dark": "#8f8f99"}
# Pass as fontfamily= to set_title or suptitle: headline face first, Inter for any glyph it lacks.
TITLE_FONT = ["Plus Jakarta Sans", "Inter"]


def use(theme: str = "light") -> None:
    if theme not in SERIES:
        raise ValueError(f"theme must be 'light' or 'dark', not {theme!r}")
    for ttf in sorted((HERE / "fonts").glob("*.ttf")):
        font_manager.fontManager.addfont(str(ttf))
    plt.style.use(HERE / f"kit-{theme}.mplstyle")

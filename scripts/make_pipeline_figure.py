"""Draw the seven-stage pipeline figure for the final report.

AI-assisted: written with Claude Code (Anthropic); reviewed by the team.

Run:  .venv/bin/python scripts/make_pipeline_figure.py

Writes docs/figures/pipeline.svg (hand-written SVG, no plotting library) and,
if Google Chrome is installed, converts it to pipeline.pdf (vector, for the
paper) and pipeline.png (3x resolution) with headless Chrome.

Layout follows the system diagram: stages 1-4 are a straight build line;
retrieval (5) starts from the index and feeds generation (6); evaluation (7)
sends questions to retrieval and scores the cited answers that come back.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "figures"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

W, H = 760, 326                    # figure size in CSS pixels (about 6.5 x 2.8 in at 1:1)
NW, NH = 128, 48                   # node size
COLS = [20, 218, 416, 614]         # node x positions (equal gaps of 70)
FONT = "'Times New Roman', Times, 'Nimbus Roman', serif"

# name -> (x, y, height)
NODES = {
    "1. Ingestion":  (COLS[0], 30, NH),
    "2. Chunking":   (COLS[1], 30, NH),
    "3. Embedding":  (COLS[2], 30, NH),
    "4. Indexing":   (COLS[3], 30, NH),
    "5. Retrieval":  (COLS[3], 160, NH),
    "6. Generation": (COLS[3], 260, NH),
    "7. Evaluation": (COLS[1], 160, 148),
}


def node(name: str) -> str:
    x, y, h = NODES[name]
    return (f'<rect x="{x}" y="{y}" width="{NW}" height="{h}" fill="#fff" stroke="#000" '
            f'stroke-width="1.2"/>'
            f'<text x="{x + NW / 2}" y="{y + h / 2 + 5}" text-anchor="middle" '
            f'font-size="15">{name}</text>')


def arrow(points: list[tuple[float, float]], label: str, lx: float, ly: float,
          anchor: str = "middle") -> str:
    d = "M" + " L".join(f"{x},{y}" for x, y in points)
    return (f'<path d="{d}" fill="none" stroke="#000" stroke-width="1.1" '
            f'marker-end="url(#arrow)"/>'
            f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" font-size="12" '
            f'font-style="italic">{label}</text>')


def build_svg() -> str:
    mid_row1 = 30 + NH / 2
    x4 = COLS[3] + NW / 2
    right7 = COLS[1] + NW
    left5 = COLS[3]
    y5 = 160 + NH / 2
    y6 = 260 + NH / 2
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'font-family="{FONT}" fill="#000">',
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#000"/></marker></defs>',
        f'<rect width="{W}" height="{H}" fill="#fff"/>',
        *(node(n) for n in NODES),
        # build line
        arrow([(COLS[0] + NW, mid_row1), (COLS[1], mid_row1)], "documents",
              (COLS[0] + NW + COLS[1]) / 2, mid_row1 - 8),
        arrow([(COLS[1] + NW, mid_row1), (COLS[2], mid_row1)], "chunks",
              (COLS[1] + NW + COLS[2]) / 2, mid_row1 - 8),
        arrow([(COLS[2] + NW, mid_row1), (COLS[3], mid_row1)], "vectors",
              (COLS[2] + NW + COLS[3]) / 2, mid_row1 - 8),
        # query path
        arrow([(x4, 30 + NH), (x4, 160)], "index search", x4 + 8, 124, "start"),
        arrow([(x4, 160 + NH), (x4, 260)], "top-5 chunks", x4 + 8, 238, "start"),
        # evaluation loop
        arrow([(right7, y5), (left5, y5)], "questions", (right7 + left5) / 2, y5 - 8),
        arrow([(left5, y6), (right7, y6)], "cited answers", (right7 + left5) / 2, y6 - 8),
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


def convert(svg_path: Path) -> list[Path]:
    """SVG -> PDF and PNG with headless Chrome; skipped if Chrome is missing."""
    chrome = CHROME if Path(CHROME).exists() else shutil.which("google-chrome")
    if not chrome:
        print("Chrome not found: wrote the SVG only")
        return []
    page = (f"<!DOCTYPE html><html><head><style>@page{{size:{W}px {H}px;margin:0}}"
            f"html,body{{margin:0;background:#fff}}svg{{display:block}}</style></head>"
            f"<body>{svg_path.read_text()}</body></html>")
    pdf, png = svg_path.with_suffix(".pdf"), svg_path.with_suffix(".png")
    with tempfile.TemporaryDirectory() as tmp:
        html = Path(tmp) / "figure.html"
        html.write_text(page)
        common = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                  f"--user-data-dir={tmp}/profile"]
        subprocess.run([*common, "--no-pdf-header-footer", f"--print-to-pdf={pdf}",
                        html.as_uri()], check=True, capture_output=True)
        subprocess.run([*common, f"--window-size={W},{H}", "--force-device-scale-factor=3",
                        f"--screenshot={png}", html.as_uri()], check=True, capture_output=True)
    return [pdf, png]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    svg_path = OUT / "pipeline.svg"
    svg_path.write_text(build_svg())
    for path in [svg_path, *convert(svg_path)]:
        print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

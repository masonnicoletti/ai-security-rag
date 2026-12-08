"""Draw the seven-stage pipeline schema for the slide deck (transparent PNG).

AI-assisted: written with Claude Code (Anthropic); reviewed by the team.

Run:  .venv/bin/python scripts/make_pipeline_slide.py

Writes docs/figures/pipeline_slide.svg (transparent) plus cream, framed, card and navy
versions (pipeline_slide_<name>.svg) and, with Google Chrome installed,
a 2x PNG of each. Same layout as
make_pipeline_figure.py (stages 1-4 across, 4 -> 5 -> 6 down the right,
evaluation looping with retrieval and generation), plus the SQLite database
every stage reads from and writes to. Colors and fonts follow the deck:
navy, cream, orange, Libre Franklin and EB Garamond.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "figures"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONTS = ("https://fonts.googleapis.com/css2?family=Libre+Franklin:wght@400..800"
         "&family=EB+Garamond:ital,wght@1,400..600&display=swap")

NAVY, INK, CARD = "#232B4B", "#1E2340", "#FBF8F1"
RUST, BODY, CREAM = "#A64F03", "#4A4F5E", "#F4F0E6"
PEACH, DASH = "#F2A65A", "#7B8099"
SANS = "'Libre Franklin', Arial, sans-serif"
SERIF = "'EB Garamond', Georgia, serif"

# Background versions. "transparent" is the original cut-out; the others add a
# background, a margin (M) and an optional frame. Line colors change only on navy.
LIGHT = {"line": NAVY, "label": BODY, "dash": DASH,
         "db": NAVY, "dbtop": "#323C66", "dbstroke": NAVY}
DARK = {"line": CREAM, "label": "#C9CDDB", "dash": "#9AA0BA",
        "db": "#34406E", "dbtop": "#46538A", "dbstroke": CREAM}
VARIANTS = {
    "transparent": {**LIGHT, "bg": None, "M": 0},
    "cream":       {**LIGHT, "bg": CREAM, "M": 64},
    "framed":      {**LIGHT, "bg": CREAM, "M": 72, "frame": NAVY, "inset": 24, "bar": "#E57200"},
    "card":        {**LIGHT, "bg": "#ECE6D8", "M": 112, "card": "#FDFBF6", "inset": 36},
    "navy":        {**DARK, "bg": NAVY, "M": 64, "bar": "#E57200"},
}
T = VARIANTS["transparent"]           # the version being drawn; set in main()

PAD = 12                              # margin around the drawing
W, H = 1580 + 2 * PAD, 680 + 2 * PAD  # canvas in CSS pixels
NW = 320                              # node width
COLS = [PAD, PAD + 420, PAD + 840, PAD + 1260]
ROW1, ROW2, ROW3 = PAD + 30, PAD + 300, PAD + 520
NH = 150                              # height of a two-bullet node
BUS = PAD + 240                       # y of the dashed read/write line

# key -> (number, title, bullets, x, y, height)
NODES = {
    "ingest":   ("01", "Ingestion",  ["Pinned ATLAS 2026.10", "439 docs, 1,734 links"],
                 COLS[0], ROW1, NH),
    "chunk":    ("02", "Chunking",   ["One chunk per natural unit", "2,307 chunks, ≤ 240 tokens"],
                 COLS[1], ROW1, NH),
    "embed":    ("03", "Embedding",  ["MiniLM and BGE", "Normalized 384-d vectors"],
                 COLS[2], ROW1, NH),
    "index":    ("04", "Indexing",   ["FAISS HNSW, efSearch 64", "Exact numpy baseline"],
                 COLS[3], ROW1, NH),
    "retrieve": ("05", "Retrieval",  ["Embed query, top-k search", "Hits joined to source docs"],
                 COLS[3], ROW2, NH),
    "generate": ("06", "Generation", ["qwen2.5:7b via Ollama", "Answers cite [n] sources"],
                 COLS[3], ROW3, NH),
    "evaluate": ("07", "Evaluation", ["36 human-written questions", "Recall@k, hit@k, MRR@10",
                                      "llama3.1:8b judge"],
                 COLS[1], ROW2, ROW3 + NH - ROW2),
}


def node(num: str, title: str, bullets: list[str], x: float, y: float, h: float) -> str:
    out = [
        f'<rect x="{x}" y="{y}" width="{NW}" height="{h}" fill="{CARD}" stroke="{NAVY}" '
        f'stroke-width="1.5"/>',
        f'<rect x="{x}" y="{y}" width="{NW}" height="7" fill="{NAVY}"/>',
        f'<text x="{x + 20}" y="{y + 48}" font-size="28" font-weight="800" fill="{INK}" '
        f'letter-spacing="-0.4"><tspan fill="{RUST}" font-weight="700">{num}</tspan>'
        f'<tspan dx="12">{title}</tspan></text>',
    ]
    for i, line in enumerate(bullets):
        by = y + 88 + i * 30
        out.append(f'<circle cx="{x + 25}" cy="{by - 6}" r="3.5" fill="{RUST}"/>'
                   f'<text x="{x + 38}" y="{by}" font-size="20" fill="{BODY}">{line}</text>')
    return "".join(out)


def database() -> str:
    x, y, w, h, ry = COLS[0], ROW2, NW, ROW3 + NH - ROW2, 26
    cx = x + w / 2
    body = (f'M{x},{y} L{x},{y + h - ry} A{w / 2},{ry} 0 0 0 {x + w},{y + h - ry} '
            f'L{x + w},{y} Z')
    lines = ["documents · doc_links", "chunks · embeddings", "index_rows",
             "eval_questions", "eval_relevance"]
    out = [
        f'<path d="{body}" fill="{T["db"]}" stroke="{T["dbstroke"]}" stroke-width="2"/>',
        f'<ellipse cx="{cx}" cy="{y}" rx="{w / 2}" ry="{ry}" fill="{T["dbtop"]}" '
        f'stroke="{T["dbstroke"]}" stroke-width="2"/>',
        f'<text x="{x + 24}" y="{y + 74}" font-size="30" font-weight="800" fill="{CREAM}">'
        f'SQLite</text>',
        f'<text x="{x + 24}" y="{y + 104}" font-size="20" fill="{PEACH}" font-weight="600">'
        f'data/atlas.db · source of truth</text>',
    ]
    for i, line in enumerate(lines):
        out.append(f'<text x="{x + 24}" y="{y + 150 + i * 30}" font-size="20" fill="{CREAM}">'
                   f'{line}</text>')
    return "".join(out)


def arrow(points: list[tuple[float, float]], label: str, lx: float, ly: float,
          anchor: str = "middle") -> str:
    d = "M" + " L".join(f"{px},{py}" for px, py in points)
    return (f'<path d="{d}" fill="none" stroke="{T["line"]}" stroke-width="2.5" '
            f'marker-end="url(#head)"/>'
            f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" font-family="{SERIF}" '
            f'font-style="italic" font-size="20" fill="{T["label"]}">{label}</text>')


def dashed(x1: float, y1: float, x2: float, y2: float) -> str:
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{T["dash"]}" '
            f'stroke-width="2" stroke-dasharray="7 6"/>')


def build_svg() -> str:
    mid1 = ROW1 + NH / 2
    x4 = COLS[3] + NW / 2
    right7, left5 = COLS[1] + NW, COLS[3]
    y5, y6 = ROW2 + 70, ROW3 + NH / 2 + 10
    stem = 60                                  # dashed stems sit 60px in from a node's left
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" '
        f'height="{H}" font-family="{SANS}" role="img" aria-label="Seven-stage RAG pipeline '
        f'over a SQLite database">',
        f'<defs><marker id="head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" '
        f'markerHeight="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{T["line"]}"/>'
        f'</marker></defs>',
        # read/write bus: stages 1-4 above it; database, evaluation, retrieval below it
        dashed(COLS[0] + stem, BUS, COLS[3] + stem, BUS),
        *(dashed(c + stem, ROW1 + NH, c + stem, BUS) for c in COLS),
        dashed(COLS[0] + stem, BUS, COLS[0] + stem, ROW2 - 26),
        dashed(COLS[1] + stem, BUS, COLS[1] + stem, ROW2),
        dashed(COLS[3] + stem, BUS, COLS[3] + stem, ROW2),
        f'<text x="{(COLS[1] + COLS[2]) / 2 + stem}" y="{BUS - 10}" text-anchor="middle" '
        f'font-family="{SERIF}" font-style="italic" font-size="22" fill="{T["dash"]}">'
        f'reads &amp; writes tables</text>',
        database(),
        *(node(*spec) for spec in NODES.values()),
        # build line
        arrow([(COLS[0] + NW, mid1), (COLS[1] - 4, mid1)], "documents",
              (COLS[0] + NW + COLS[1]) / 2, mid1 - 12),
        arrow([(COLS[1] + NW, mid1), (COLS[2] - 4, mid1)], "chunks",
              (COLS[1] + NW + COLS[2]) / 2, mid1 - 12),
        arrow([(COLS[2] + NW, mid1), (COLS[3] - 4, mid1)], "vectors",
              (COLS[2] + NW + COLS[3]) / 2, mid1 - 12),
        # query path
        arrow([(x4, ROW1 + NH), (x4, ROW2 - 4)], "index search", x4 + 14, BUS + 22, "start"),
        arrow([(x4, ROW2 + NH), (x4, ROW3 - 4)], "top-5 chunks", x4 + 14, ROW2 + NH + 44,
              "start"),
        # evaluation loop
        arrow([(right7, y5), (left5 - 4, y5)], "questions", (right7 + left5) / 2, y5 - 12),
        arrow([(left5, y6), (right7 + 4, y6)], "cited answers", (right7 + left5) / 2, y6 - 12),
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


def framed(inner: str) -> tuple[str, int, int]:
    """Place the diagram on the current version's background, margin and frame."""
    m = T["M"]
    if T["bg"] is None:
        return inner, W, H
    fw, fh = W + 2 * m, H + 2 * m
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fw} {fh}" width="{fw}" '
             f'height="{fh}">',
             f'<rect width="{fw}" height="{fh}" fill="{T['bg']}"/>']
    if "card" in T:                       # raised white card with a soft shadow
        i = T["inset"]
        parts += [
            '<defs><filter id="shadow" x="-10%" y="-10%" width="120%" height="130%">'
            '<feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#232B4B" '
            'flood-opacity="0.16"/></filter></defs>',
            f'<rect x="{i}" y="{i}" width="{fw - 2 * i}" height="{fh - 2 * i}" rx="22" '
            f'fill="{T['card']}" stroke="#D8D1C1" stroke-width="1.5" filter="url(#shadow)"/>',
        ]
    if "frame" in T:                      # thin navy rule inset from the edge
        i = T["inset"]
        parts.append(f'<rect x="{i}" y="{i}" width="{fw - 2 * i}" height="{fh - 2 * i}" '
                     f'fill="none" stroke="{T['frame']}" stroke-width="3"/>')
    if "bar" in T:                        # the deck's orange accent bar, top left
        i = T.get("inset", 0)
        parts.append(f'<rect x="{i}" y="{i}" width="300" height="10" fill="{T['bar']}"/>')
    body = inner.split(">", 1)[1].rsplit("</svg>", 1)[0]   # drop the inner <svg> wrapper
    parts += [f'<svg x="{m}" y="{m}" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
              f'font-family="{SANS}">{body}</svg>', "</svg>"]
    return "\n".join(parts) + "\n", fw, fh


def convert(svg_path: Path, w: int, h: int) -> Path | None:
    """SVG -> PNG at 2x with headless Chrome; skipped if Chrome is missing."""
    chrome = CHROME if Path(CHROME).exists() else shutil.which("google-chrome")
    if not chrome:
        print("Chrome not found: wrote the SVG only")
        return None
    page = (f'<!DOCTYPE html><html><head><link rel="stylesheet" href="{FONTS}">'
            f"<style>html,body{{margin:0;background:transparent}}svg{{display:block}}</style>"
            f"</head><body>{svg_path.read_text()}</body></html>")
    png = svg_path.with_suffix(".png")
    with tempfile.TemporaryDirectory() as tmp:
        html = Path(tmp) / "figure.html"
        html.write_text(page)
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--user-data-dir={tmp}/profile", "--default-background-color=00000000",
                        "--virtual-time-budget=10000", f"--window-size={w},{h}",
                        "--force-device-scale-factor=2", f"--screenshot={png}", html.as_uri()],
                       check=True, capture_output=True)
    return png


def main() -> None:
    global T
    OUT.mkdir(parents=True, exist_ok=True)
    for name, theme in VARIANTS.items():
        T = theme
        stem = "pipeline_slide" if name == "transparent" else f"pipeline_slide_{name}"
        svg, w, h = framed(build_svg())
        svg_path = OUT / f"{stem}.svg"
        svg_path.write_text(svg)
        for path in [svg_path, convert(svg_path, w, h)]:
            if path:
                print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

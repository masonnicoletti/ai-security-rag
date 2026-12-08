"""Draw the failure-analysis table for the slide deck as PNG images.

AI-assisted: written with Claude Code (Anthropic); reviewed by the team.

Run:  .venv/bin/python scripts/make_failure_slide.py

Writes docs/figures/failure_slide.svg (transparent background) plus cream and
navy versions (failure_slide_<name>.svg) and, with Google Chrome installed, a
2x PNG of each. The rows summarize docs/failure_analysis.md (probe outcomes
from scripts/failure_probes.py). Styling matches make_pipeline_slide.py.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "figures"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONTS = "https://fonts.googleapis.com/css2?family=Libre+Franklin:wght@400..800&display=swap"
SANS = "'Libre Franklin', Arial, sans-serif"

NAVY, INK, CARD, CREAM = "#232B4B", "#1E2340", "#FBF8F1", "#F4F0E6"
ORANGE, RUST, BODY, MUTED, RULE = "#E57200", "#A64F03", "#4A4F5E", "#7B8099", "#D8D1C1"

# strategy, (MiniLM result, detail), (BGE result, detail), what failed
ROWS = [
    ("Nonexistent document",      ("Fail", "fabricated"), ("Pass", "refused"),        "Generation"),
    ("Cross-document comparison", ("Fail", "missed one"), ("Pass", "found both"),     "Retrieval"),
    ("Indirect description",      ("Pass", "rank 3"),     ("Pass", "rank 4"),         "Nothing"),
    ("Multi-document keyword",    ("Fail", "unsupported"), ("Partial", "incomplete"), "Retrieval depth"),
    ("Misleading keyword",        ("Pass", "rank 2"),     ("Pass", "rank 1"),         "Nothing"),
    ("Absent from corpus",        ("Pass", "refused"),    ("Pass", "refused"),        "Nothing"),
]

PAD = 12
COLX = [0, 470, 900, 1330]            # column starts, relative to the table
TW = 1640                             # table width
HEAD, ROWH, FOOT = 72, 86, 80
W = TW + 2 * PAD
H = HEAD + ROWH * len(ROWS) + FOOT + 2 * PAD

VARIANTS = {"transparent": (None, 0), "cream": (CREAM, 64), "navy": (NAVY, 64)}


def badge(kind: str, detail: str, x: float, cy: float) -> str:
    """A labeled pill (Pass / Fail / Partial) followed by the detail text."""
    w, h = 112, 40
    if kind == "Pass":
        pill = f'fill="{NAVY}"'
        color = CREAM
    elif kind == "Fail":
        pill = f'fill="{ORANGE}"'
        color = INK
    else:                                 # Partial: outlined, dashed
        pill = f'fill="{CARD}" stroke="{ORANGE}" stroke-width="2.5" stroke-dasharray="6 4"'
        color = RUST
    return (f'<rect x="{x}" y="{cy - h / 2}" width="{w}" height="{h}" rx="20" {pill}/>'
            f'<text x="{x + w / 2}" y="{cy + 7}" text-anchor="middle" font-size="20" '
            f'font-weight="700" fill="{color}" letter-spacing="0.5">{kind}</text>'
            f'<text x="{x + w + 18}" y="{cy + 8}" font-size="24" fill="{BODY}">{detail}</text>')


def build_svg() -> str:
    x0, y0 = PAD, PAD
    rows_h = ROWH * len(ROWS)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'font-family="{SANS}" role="img" aria-label="Failure analysis: six stress tests by '
        f'embedding model">',
        # header band
        f'<rect x="{x0}" y="{y0}" width="{TW}" height="{HEAD}" fill="{NAVY}"/>',
    ]
    for label, cx in zip(["Strategy", "MiniLM", "BGE", "What failed"], COLX):
        parts.append(f'<text x="{x0 + cx + 28}" y="{y0 + 46}" font-size="26" font-weight="800" '
                     f'fill="{CREAM}">{label}</text>')
    # body
    top = y0 + HEAD
    parts.append(f'<rect x="{x0}" y="{top}" width="{TW}" height="{rows_h + FOOT}" fill="{CARD}"/>')
    for i, (strategy, mini, bge, failed) in enumerate(ROWS):
        y = top + i * ROWH
        cy = y + ROWH / 2
        if i:
            parts.append(f'<line x1="{x0}" y1="{y}" x2="{x0 + TW}" y2="{y}" stroke="{RULE}" '
                         f'stroke-width="1.5"/>')
        parts.append(f'<text x="{x0 + COLX[0] + 28}" y="{cy + 9}" font-size="26" '
                     f'font-weight="700" fill="{INK}">{strategy}</text>')
        parts.append(badge(*mini, x0 + COLX[1] + 28, cy))
        parts.append(badge(*bge, x0 + COLX[2] + 28, cy))
        stage = (f'font-weight="400" font-style="italic" fill="{MUTED}"' if failed == "Nothing"
                 else f'font-weight="700" fill="{RUST}"')
        parts.append(f'<text x="{x0 + COLX[3] + 28}" y="{cy + 9}" font-size="26" {stage}>'
                     f'{failed}</text>')
    # totals row
    fy = top + rows_h
    parts += [
        f'<rect x="{x0}" y="{fy}" width="{TW}" height="{FOOT}" fill="{CREAM}"/>',
        f'<line x1="{x0}" y1="{fy}" x2="{x0 + TW}" y2="{fy}" stroke="{NAVY}" stroke-width="3"/>',
        f'<text x="{x0 + COLX[0] + 28}" y="{fy + 50}" font-size="26" font-weight="800" '
        f'fill="{INK}">Passed</text>',
        f'<text x="{x0 + COLX[1] + 28}" y="{fy + 50}" font-size="26" fill="{INK}">'
        f'<tspan font-weight="800">3 of 6</tspan><tspan fill="{BODY}"> · 3 failed</tspan></text>',
        f'<text x="{x0 + COLX[2] + 28}" y="{fy + 50}" font-size="26" fill="{INK}">'
        f'<tspan font-weight="800">5 of 6</tspan><tspan fill="{BODY}"> · 1 partial</tspan></text>',
        # outer frame and the deck's orange accent on top
        f'<rect x="{x0}" y="{y0}" width="{TW}" height="{HEAD + rows_h + FOOT}" fill="none" '
        f'stroke="{NAVY}" stroke-width="2"/>',
        f'<rect x="{x0}" y="{y0 - 8}" width="300" height="8" fill="{ORANGE}"/>',
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


def framed(inner: str, bg: str | None, m: int) -> tuple[str, int, int]:
    if bg is None:
        return inner, W, H
    fw, fh = W + 2 * m, H + 2 * m
    body = inner.split(">", 1)[1].rsplit("</svg>", 1)[0]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fw} {fh}" width="{fw}" '
            f'height="{fh}"><rect width="{fw}" height="{fh}" fill="{bg}"/>'
            f'<svg x="{m}" y="{m}" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="{SANS}">{body}</svg></svg>\n', fw, fh)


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
    OUT.mkdir(parents=True, exist_ok=True)
    inner = build_svg()
    for name, (bg, m) in VARIANTS.items():
        stem = "failure_slide" if name == "transparent" else f"failure_slide_{name}"
        svg, w, h = framed(inner, bg, m)
        svg_path = OUT / f"{stem}.svg"
        svg_path.write_text(svg)
        for path in [svg_path, convert(svg_path, w, h)]:
            if path:
                print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

"""Flowchart of the BENTH-MARC pipeline, for the manuscript or its supplement.

Writes Figures/pipeline_flowchart.png (600 dpi), .pdf and .svg (text kept as text, so it can be edited). Reads no
data: the boxes below summarize the 23 steps of run_pipeline.py (`python run_pipeline.py --list`; details in
workflow.xlsx, sheet Steps). Change a text in SOURCES, BOXES or REFERENCES and rerun; box heights follow the number
of text lines, and the script warns when a text is wider than its box.

    python Manuscript/pipeline_flowchart.py               # writes to Figures/
    python Manuscript/pipeline_flowchart.py <output_dir>  # e.g. a scratch folder

SHOW_STEP_NUMBERS = False leaves out the small grey step numbers (top left of each box) and their legend entry.
Width 183 mm (a double-column figure); colours are those of manuscript_figures.ipynb.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Wedge

ROOT = Path(__file__).resolve().parents[1]
if not (ROOT / "run_pipeline.py").exists():
    sys.exit(f"Repository root not found: {ROOT} has no run_pipeline.py")
OUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Figures"
NAME = "pipeline_flowchart"
SHOW_STEP_NUMBERS = True

# ---- Content ---------------------------------------------------------------------------------------------------
# phase = index in PHASES; steps = steps of run_pipeline.py; review = the step stops until a curator has decided
# new cases (datasets, names, taxa, gear strings, count/density candidates, duplicates, land positions).
PHASES = ["Collect", "Harmonize", "Validate taxa", "Complete and clean records", "Add spatial context", "Publish"]
INPUT_LINE = "Records of invertebrate phyla in the Arctic Large Marine Ecosystems (LMEs)"
SOURCES = [("GBIF", "API download"), ("OBIS", "API download"), ("CRITTERBASE", "portal export"),
           ("OGSL", "Darwin Core export")]
BOXES = [
    dict(id="screen", phase=0, steps="1–3", review=True, under_sources=(0, 1),
         title="Filter downloads, screen datasets",
         lines=["no absences, fossils or imprecise positions;", "curator keeps or removes each dataset"]),
    dict(id="harmonize", phase=1, steps="4–8", review=True,
         title="Harmonize each source",
         lines=["common Darwin Core columns and units; WoRMS AphiaIDs for GBIF records"]),
    dict(id="merge", phase=1, steps="9", review=True,
         title="Merge the four sources",
         lines=["remove the datasets screened out; correct or remove single records"]),
    dict(id="worms", phase=2, steps="10–11", review=True,
         title="Look up every taxon in WoRMS",
         lines=["accepted name, classification, environment, extinct status, functional group, parasitism"]),
    dict(id="taxa", phase=2, steps="12–13", review=True,
         title="Apply the taxon filter",
         lines=["remove pelagic, terrestrial, freshwater, extinct and parasitic taxa;",
                "the filter itself is checked against WoRMS;",
                "curator removes records whose coordinates contradict their country"]),
    dict(id="dates", phase=3, steps="14",
         title="Fill missing dates",
         lines=["year, month and day from verbatim dates, source records and the dataset"]),
    dict(id="recovery", phase=3, steps="16", review=True,
         title="Recover quantities",
         lines=["counts, densities, biomass, sampled area and gear from source fields and eMoF"]),
    dict(id="gear", phase=3, steps="17", review=True,
         title="Classify sampling gear",
         lines=["remove records from pelagic gear, medusae and coarse identifications"]),
    dict(id="absences", phase=3, steps="18", review=True,
         title="Remove absences",
         lines=["zero counts that mark absence; other zeros are kept and flagged"]),
    dict(id="duplicates", phase=3, steps="19", review=True,
         title="Remove duplicates",
         lines=["copies of a dataset in several sources: the largest is kept and filled from the others;",
                "then duplicate stations (same position, date and taxon list), then single records",
                "shared by two datasets, where the curator has confirmed the overlap"]),
    dict(id="lme", phase=4, steps="20", review=True,
         title="Assign Arctic LMEs",
         lines=["remove records outside the LMEs and positions on land"]),
    dict(id="depth", phase=4, steps="15, 21",
         title="Add seafloor depth",
         lines=["GEBCO depth of every record, used to check the recorded depths"]),
    dict(id="geo", phase=4, steps="22",
         title="Add seafloor geomorphology",
         lines=["shelf, slope, ridge, abyssal plain and other categories"]),
    dict(id="final", phase=5, steps="23", review=True,
         title="Finalize",
         lines=["dataset table (licence, DOI, citation); Darwin Core names; event dates;",
                "flag categories"]),
    dict(id="output", phase=5, output=True,
         title="BENTH-MARC",
         lines=["occurrence records (Parquet; one CSV per LME) and dataset table"]),
]
# The box sits level with the first target; several targets share a dashed line.
REFERENCES = [
    dict(title="WoRMS", lines=["World Register of", "Marine Species"], targets=["worms", "harmonize", "taxa"]),
    dict(title="Arctic LME boundaries", lines=["PAME"], targets=["lme"]),
    dict(title="GEBCO grid", lines=["General Bathymetric", "Chart of the Oceans"], targets=["depth"]),
    dict(title="Seafloor geomorphology", lines=["Harris et al. (2014)"], targets=["geo"]),
]

# ---- Style -----------------------------------------------------------------------------------------------------
PHASE_COLORS = ["#2C3E50", "#516C7B", "#7799A6", "#9DC8D2", "#8F91A9", "#815A7F"]  # ramp of manuscript_figures
GOLD, NAVY = "#F1C40F", "#2C3E50"
INK, INK_SOFT, ARROW, STEP_INK = "#1A1A1A", "#3D3D3D", "#4D4D4D", "#8A8A8A"
REF_FILL, REF_EDGE = "#F2F2F2", "#9A9A9A"

W = 7.2                                  # figure width, in (183 mm)
STRIP_X, STRIP_W = 0.05, 0.30            # phase strips
MAIN_X0, MAIN_X1 = 0.48, 5.40            # process boxes
REF_X0, REF_X1 = 5.74, 7.15              # reference data and legend
BUS_X = (MAIN_X1 + REF_X0) / 2
SOURCE_GAP = 0.12
TITLE_PT, DETAIL_PT, STEP_PT, PHASE_PT, REF_TITLE_PT, REF_PT, LEGEND_PT = 7.5, 6.6, 5.5, 7.5, 7.0, 6.3, 6.2
TITLE_LINE, DETAIL_LINE, PAD = 0.135, 0.112, 0.07
GAP, PHASE_GAP, INPUT_H, TOP, BOTTOM = 0.15, 0.24, 0.20, 0.06, 0.06
OUTPUT_TITLE_PT, OUTPUT_TITLE_LINE = 9.0, 0.17

try:
    font_manager.findfont(font_manager.FontProperties(family="Arial"), fallback_to_default=False)
    FONT = "Arial"  # the manuscript's sans font
except ValueError:
    FONT = "DejaVu Sans"
plt.rcParams.update({"font.family": FONT, "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none"})


def luminance(color):
    """Relative luminance (WCAG)."""
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in mcolors.to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted([luminance(a), luminance(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def text_on(color):
    return "white" if contrast(color, "white") >= contrast(color, INK) else INK


def tint(color, target=0.76):
    """The colour mixed with white until its relative luminance reaches target (equally light fills)."""
    rgb = mcolors.to_rgb(color)
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if luminance(tuple(c + (1 - c) * mid for c in rgb)) < target:
            lo = mid
        else:
            hi = mid
    return tuple(c + (1 - c) * hi for c in rgb)


def box_height(n_lines, title_line=TITLE_LINE):
    return 2 * PAD + title_line + n_lines * DETAIL_LINE


# ---- Layout (y = 0 at the top, negative downwards; shifted at the end) -----------------------------------------
source_w = (MAIN_X1 - MAIN_X0 - 3 * SOURCE_GAP) / 4
source_x = [MAIN_X0 + i * (source_w + SOURCE_GAP) for i in range(4)]
rows = [dict(id="sources", phase=0)] + BOXES
cursor = -TOP - INPUT_H
previous = None
for row in rows:
    if previous is not None:
        cursor -= GAP if row["phase"] == previous else PHASE_GAP
    if row["id"] == "sources":
        h = box_height(1)
    elif row.get("output"):
        h = box_height(len(row["lines"]), OUTPUT_TITLE_LINE)
    else:
        h = box_height(len(row["lines"]))
    row["y1"], row["y0"] = cursor, cursor - h
    if "under_sources" in row:
        first, last = row["under_sources"]
        row["x0"], row["x1"] = source_x[first], source_x[last] + source_w
    else:
        row["x0"], row["x1"] = MAIN_X0, MAIN_X1
    cursor -= h
    previous = row["phase"]
H = -cursor + BOTTOM
for row in rows:
    row["y0"] += H
    row["y1"] += H
    row["yc"] = (row["y0"] + row["y1"]) / 2
by_id = {row["id"]: row for row in rows}

fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
checks = []  # (text, x0, x1) that must fit between x0 and x1
titles = {}  # (box x0, box y1): title text


def rounded(x0, y0, x1, y1, face, edge, lw=0.8, z=2):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=0.045",
                                facecolor=face, edgecolor=edge, linewidth=lw, zorder=z))


def write_box(x0, x1, y1, title, lines, title_pt=TITLE_PT, detail_pt=DETAIL_PT, title_line=TITLE_LINE,
              color=INK, detail_color=INK_SOFT):
    xc = (x0 + x1) / 2
    t = ax.text(xc, y1 - PAD - title_line / 2, title, ha="center", va="center_baseline", fontsize=title_pt,
                fontweight="bold", color=color, zorder=5)
    checks.append((t, x0, x1))
    titles[(x0, y1)] = t
    for i, line in enumerate(lines):
        t = ax.text(xc, y1 - PAD - title_line - (i + 0.5) * DETAIL_LINE, line, ha="center",
                    va="center_baseline", fontsize=detail_pt, color=detail_color, zorder=5)
        checks.append((t, x0, x1))


def arrow(x0, y0, x1, y1, dashed=False, color=ARROW, lw=0.9):
    if dashed:  # dashed shaft, solid head
        head = 0.07
        dx, dy = x1 - x0, y1 - y0
        length = (dx ** 2 + dy ** 2) ** 0.5
        xm, ym = x1 - dx / length * head, y1 - dy / length * head
        ax.plot([x0, xm], [y0, ym], color=color, linewidth=lw, linestyle=(0, (3, 2)), zorder=3,
                solid_capstyle="butt", dash_capstyle="butt")
        x0, y0 = xm, ym
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=8, color=color,
                                 linewidth=lw, shrinkA=0, shrinkB=0, zorder=3))


def review_badge(x, y, r=0.072):
    ax.add_patch(Circle((x, y), r, facecolor=GOLD, edgecolor=NAVY, linewidth=0.6, zorder=6))
    ax.add_patch(Circle((x, y + 0.27 * r), 0.23 * r, facecolor=NAVY, edgecolor="none", zorder=7))
    ax.add_patch(Wedge((x, y - 0.55 * r), 0.45 * r, 0, 180, facecolor=NAVY, edgecolor="none", zorder=7))


# Phase strips
for p, name in enumerate(PHASES):
    members = [row for row in rows if row["phase"] == p]
    top, bottom = max(r["y1"] for r in members), min(r["y0"] for r in members)
    color = PHASE_COLORS[p]
    rounded(STRIP_X, bottom, STRIP_X + STRIP_W, top, color, "none", lw=0)
    t = ax.text(STRIP_X + STRIP_W / 2, (top + bottom) / 2, f"{p + 1}   {name}", rotation=90, ha="center",
                va="center", fontsize=PHASE_PT, fontweight="bold", color=text_on(color), zorder=5)
    checks.append((t, ("strip", bottom, top)))

# Input line and sources
src = by_id["sources"]
ax.text((MAIN_X0 + MAIN_X1) / 2, src["y1"] + INPUT_H / 2, INPUT_LINE, ha="center", va="center", fontsize=DETAIL_PT,
        style="italic", color=INK_SOFT)
for x, (title, line) in zip(source_x, SOURCES):
    rounded(x, src["y0"], x + source_w, src["y1"], tint(PHASE_COLORS[0]), PHASE_COLORS[0])
    write_box(x, x + source_w, src["y1"], title, [line])

# Process boxes
for row in BOXES:
    color = PHASE_COLORS[row["phase"]]
    if row.get("output"):
        rounded(row["x0"], row["y0"], row["x1"], row["y1"], color, color, lw=0.8)
        write_box(row["x0"], row["x1"], row["y1"], row["title"], row["lines"], title_pt=OUTPUT_TITLE_PT,
                  detail_pt=DETAIL_PT + 0.4, title_line=OUTPUT_TITLE_LINE, color=text_on(color),
                  detail_color=text_on(color))
        continue
    rounded(row["x0"], row["y0"], row["x1"], row["y1"], tint(color), color)
    write_box(row["x0"], row["x1"], row["y1"], row["title"], row["lines"])
    if SHOW_STEP_NUMBERS and row.get("steps"):
        t = ax.text(row["x0"] + 0.06, row["y1"] - 0.045, row["steps"], ha="left", va="top", fontsize=STEP_PT,
                    color=STEP_INK, zorder=5)
        row["step_text"] = t
    if row.get("review"):
        review_badge(row["x1"] - 0.01, row["y1"] - 0.01)

# Flow arrows
for i in (0, 1):  # GBIF, OBIS -> screening
    xc = source_x[i] + source_w / 2
    arrow(xc, src["y0"], xc, by_id["screen"]["y1"])
for i in (2, 3):  # CRITTERBASE, OGSL -> harmonize (curated sources need no dataset screening)
    xc = source_x[i] + source_w / 2
    arrow(xc, src["y0"], xc, by_id["harmonize"]["y1"])
screen = by_id["screen"]
arrow((screen["x0"] + screen["x1"]) / 2, screen["y0"], (screen["x0"] + screen["x1"]) / 2, by_id["harmonize"]["y1"])
spine = BOXES[1:]
xc_main = (MAIN_X0 + MAIN_X1) / 2
for upper, lower in zip(spine, spine[1:]):
    arrow(xc_main, upper["y0"], xc_main, lower["y1"])

# Reference data
for ref in REFERENCES:
    targets = [by_id[t] for t in ref["targets"]]
    h = 2 * PAD + 0.125 + len(ref["lines"]) * 0.105
    yc = targets[0]["yc"]
    rounded(REF_X0, yc - h / 2, REF_X1, yc + h / 2, REF_FILL, REF_EDGE, lw=0.7)
    t = ax.text((REF_X0 + REF_X1) / 2, yc + h / 2 - PAD - 0.0625, ref["title"], ha="center", va="center_baseline",
                fontsize=REF_TITLE_PT, fontweight="bold", color=INK, zorder=5)
    checks.append((t, REF_X0, REF_X1))
    for i, line in enumerate(ref["lines"]):
        t = ax.text((REF_X0 + REF_X1) / 2, yc + h / 2 - PAD - 0.125 - (i + 0.5) * 0.105, line, ha="center",
                    va="center_baseline", fontsize=REF_PT, color=INK_SOFT, zorder=5)
        checks.append((t, REF_X0, REF_X1))
    if len(targets) == 1:
        arrow(REF_X0, yc, targets[0]["x1"], yc, dashed=True, color=REF_EDGE)
    else:  # one line to a vertical bus, short arrows into every target
        ys = [tg["yc"] for tg in targets]
        ax.plot([REF_X0, BUS_X], [yc, yc], color=REF_EDGE, linewidth=0.9, linestyle=(0, (3, 2)), zorder=3)
        ax.plot([BUS_X, BUS_X], [min(ys), max(ys)], color=REF_EDGE, linewidth=0.9, linestyle=(0, (3, 2)), zorder=3)
        for tg in targets:
            arrow(BUS_X, tg["yc"], tg["x1"], tg["yc"], dashed=True, color=REF_EDGE)

# Legend, beside the last phase
top, bottom = by_id["final"]["y1"], by_id["output"]["y0"]
rounded(REF_X0, bottom, REF_X1, top, "white", "#C8C8C8", lw=0.6)
icon_x, text_x, line_h = REF_X0 + 0.15, REF_X0 + 0.30, 0.10
entries = [("badge", ["Curator review: the step", "stops until new cases", "are decided"]),
           ("dashed", ["Reference data"])]
if SHOW_STEP_NUMBERS:
    entries.append(("steps", ["Steps of run_pipeline.py"]))
block = sum(len(lines) for _, lines in entries) * line_h + (len(entries) - 1) * 0.07
y = (top + bottom) / 2 + block / 2
for kind, lines in entries:
    yc = y - len(lines) * line_h / 2
    if kind == "badge":
        review_badge(icon_x, yc, r=0.06)
    elif kind == "dashed":
        arrow(icon_x - 0.10, yc, icon_x + 0.10, yc, dashed=True, color=REF_EDGE)
    else:
        ax.text(icon_x, yc, "4–8", ha="center", va="center", fontsize=STEP_PT, color=STEP_INK)
    for i, line in enumerate(lines):
        t = ax.text(text_x, y - (i + 0.5) * line_h, line, ha="left", va="center_baseline", fontsize=LEGEND_PT,
                    color=INK_SOFT, zorder=5)
        checks.append((t, REF_X0, REF_X1))
    y -= len(lines) * line_h + 0.07

# ---- Checks and output -----------------------------------------------------------------------------------------
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
to_data = ax.transData.inverted()
problems = []
for check in checks:
    t = check[0]
    (bx0, by0), (bx1, by1) = to_data.transform(t.get_window_extent(renderer).get_points())
    if len(check) == 3:
        _, x0, x1 = check
        if bx0 < x0 + 0.04 or bx1 > x1 - 0.04:
            problems.append(f"too wide for its box: {t.get_text()!r} ({bx1 - bx0:.2f} in, box {x1 - x0 - 0.08:.2f} in)")
    elif check[1][0] == "strip":
        _, bottom, top = check[1]
        if by0 < bottom + 0.04 or by1 > top - 0.04:
            problems.append(f"phase label longer than its strip: {t.get_text()!r}")
for row in BOXES:  # the step number must keep 0.05 in from the title
    if "step_text" not in row:
        continue
    step_x1 = to_data.transform(row["step_text"].get_window_extent(renderer).get_points())[1][0]
    title_x0 = to_data.transform(titles[(row["x0"], row["y1"])].get_window_extent(renderer).get_points())[0][0]
    if title_x0 - step_x1 < 0.05:
        problems.append(f"step number touches the title: {row['title']!r}")
for problem in problems:
    print("WARNING:", problem)

OUT_DIR.mkdir(parents=True, exist_ok=True)
for ext, kwargs in (("png", dict(dpi=600)), ("pdf", {}), ("svg", {})):
    path = OUT_DIR / f"{NAME}.{ext}"
    fig.savefig(path, facecolor="white", **kwargs)
    print("written:", path)
print(f"size: {W:.2f} x {H:.2f} in ({W * 25.4:.0f} x {H * 25.4:.0f} mm), font {FONT}")

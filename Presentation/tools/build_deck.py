"""Merge slides 2+3 (Historical + Normal) into one slide and put Monte Carlo before Backtesting.
Input deck is left untouched; writes a new file."""
import copy, sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from lxml import etree

SRC, DST, FIG = sys.argv[1], sys.argv[2], sys.argv[3]
INK, INK2, LINE, BAND = "24313C", "62717E", "E4E9ED", "F2F5F7"
GREEN, GOLD = "508277", "B2874D"

prs = Presentation(SRC)
slides = list(prs.slides)
s2, s3 = slides[1], slides[2]
by = lambda s, n: next(sh for sh in s.shapes if sh.name == n)


def txt(slide, x, y, w, h, runs, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    """runs: str, or list of paragraphs, each a list of (text, opts) tuples."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(runs, str):
        runs = [[(runs, {})]]
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for t, o in para:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = "Aptos"
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.color.rgb = RGBColor.from_string(o.get("color", color))
            if o.get("sub"):
                r._r.get_or_add_rPr().set("baseline", "-25000")
    return tb


def rect(slide, x, y, w, h, color):
    sh = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = RGBColor.from_string(color)
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def set_text(sh, new):
    """Replace the text of a one-run-per-paragraph box, keeping the first run's format."""
    p = sh.text_frame.paragraphs[0]
    p.runs[0].text = new
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


# ---------- rebuild slide 2 ----------
keep = {"TextBox 1", "TextBox 2", "TextBox 3", "TextBox 4", "Rectangle 5", "Rectangle 6",
        "TextBox 7", "TextBox 8", "Rectangle 27", "Rectangle 33", "TextBox 34"}
for sh in list(s2.shapes):
    if sh.name not in keep:
        sh._element.getparent().remove(sh._element)

set_text(by(s2, "TextBox 2"), "Yuang  ·  4 min")
set_text(by(s2, "TextBox 3"), "Historical Simulation vs Parametric Normal")
set_text(by(s2, "TextBox 4"), "What do observed losses reveal, and what does the normality assumption miss?")
set_text(by(s2, "TextBox 7"), "Source: Parts 1–2 · historical_var_es.csv · parametric_var_es.csv · "
         "historical_es99_contribution.csv · normality_tests.csv · charts redrawn from daily_returns.csv.")
tk = by(s2, "TextBox 34")
set_text(tk, "Normal tails understate extreme losses; equal weights ≠ equal tail-risk contributions.")
tk.text_frame.paragraphs[0].runs[0].font.size = Pt(18)
div = by(s2, "Rectangle 27")
div.left = Inches(6.68)

# left column
L = 0.50
txt(s2, L, 1.68, 5.95, 0.33, "Two ways to estimate tail risk", size=17, bold=True)
txt(s2, L, 2.08, 6.0, 0.34, [[("Historical   ", {"bold": True}),
                              ("VaR = empirical quantile;  ES = mean tail loss", {})]], size=15)
txt(s2, L, 2.46, 6.0, 0.34, [[("Normal   ", {"bold": True}), ("VaR", {}), ("α", {"sub": True}),
                              (" = −μ + σz", {}), ("α", {"sub": True}), (";  ES", {}), ("α", {"sub": True}),
                              (" = −μ + σφ(z", {}), ("α", {"sub": True}), (")/(1−α)", {})]], size=15)
txt(s2, L, 2.95, 5.95, 0.33, "One-day estimates · USD", size=17, bold=True)

cols = [(0.59, 1.75), (2.40, 1.0), (3.42, 1.0), (4.44, 1.0), (5.46, 1.0)]
rect(s2, L, 3.33, 5.96, 0.40, BAND)
for (x, w), t in zip(cols, ["Method", "95% VaR", "99% VaR", "95% ES", "99% ES"]):
    txt(s2, x, 3.33, w, 0.40, t, size=12, bold=True, color=INK2,
        align=PP_ALIGN.LEFT if x < 1 else PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
table = [("Historical", ["1,605", "3,108", "2,725", "4,970"], {}),
         ("Normal", ["1,847", "2,644", "2,336", "3,040"], {}),
         ("Normal vs Hist.", ["+15.0%", "−14.9%", "−14.3%", "−38.8%"], {"diff": True})]
y = 3.75
for name, vals, o in table:
    txt(s2, cols[0][0], y, cols[0][1], 0.38, name, size=14, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    for (x, w), v in zip(cols[1:], vals):
        hot = o.get("diff") and v == "−38.8%"
        txt(s2, x, y, w, 0.38, v, size=14, bold=bool(o.get("diff")),
            color=GOLD if hot else INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    y += 0.40
    rect(s2, L, y - 0.01, 5.96, 0.01, LINE)

txt(s2, L, 5.12, 1.70, 0.52, "28", size=28, bold=True, color=GOLD, anchor=MSO_ANCHOR.MIDDLE)
txt(s2, 2.25, 5.12, 4.20, 0.52, "worst days out of 2,743 set the historical 99% ES: transparent, "
    "but sensitive to tail sample size.", size=13, anchor=MSO_ANCHOR.MIDDLE)
txt(s2, L, 5.72, 1.70, 0.52, "−38.8%", size=28, bold=True, color=GOLD, anchor=MSO_ANCHOR.MIDDLE)
txt(s2, 2.25, 5.72, 4.20, 0.52, "Normal 99% ES vs historical: thin normal tails miss the extreme losses.",
    size=13, anchor=MSO_ANCHOR.MIDDLE)

# right column
R = 6.92
txt(s2, R, 1.68, 5.9, 0.33, "Diversification and 99% ES contributions", size=17, bold=True)
s2.shapes.add_picture(f"{FIG}/fig_es_contrib.png", Inches(R), Inches(2.06), width=Inches(5.90))
txt(s2, R, 3.98, 2.6, 0.42, "25.7% lower ES", size=20, bold=True, color=GREEN, anchor=MSO_ANCHOR.MIDDLE)
txt(s2, 9.55, 3.98, 3.3, 0.42, [[("35% from UNH", {"bold": True, "color": GOLD, "size": 20}),
                                  ("  (25% weight)", {"size": 13, "color": INK2})]], anchor=MSO_ANCHOR.MIDDLE)
txt(s2, R, 4.55, 5.9, 0.33, "Does normality hold?", size=17, bold=True)
s2.shapes.add_picture(f"{FIG}/fig_qq.png", Inches(R), Inches(4.92), width=Inches(3.45))
stats = [("−0.36", "Skewness"), ("16.19", "Excess kurtosis"), ("p < 0.001", "Jarque–Bera")]
for i, (v, lab) in enumerate(stats):
    yy = 4.92 + i * 0.47
    txt(s2, 10.55, yy, 1.15, 0.42, v, size=17, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    txt(s2, 11.70, yy, 1.15, 0.42, lab, size=11, color=INK2, anchor=MSO_ANCHOR.MIDDLE)

# speaker notes: combine both slides
n2 = s2.notes_slide.notes_text_frame.text.strip()
n3 = s3.notes_slide.notes_text_frame.text.strip() if s3.has_notes_slide else ""
body2 = n2.split("\n", 1)[1].strip() if "\n" in n2 else n2
body3 = n3.split("\n", 1)[1].strip() if "\n" in n3 else n3
s2.notes_slide.notes_text_frame.text = (
    "YUANG — 4 minutes (merged Historical + Parametric Normal); suggested, adapt freely.\n\n"
    "[Historical, ~2 min]\n" + body2 + "\n\n[Parametric Normal, ~2 min]\n" + body3)

# ---------- delete old slide 3, reorder, renumber ----------
sldIdLst = prs.slides._sldIdLst
ids = list(sldIdLst)
rid3 = ids[2].get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
prs.part.drop_rel(rid3)
sldIdLst.remove(ids[2])
ids = list(sldIdLst)               # now: intro, HS+N, backtest(05), diff(06), MC(04), concl(07)
order = [0, 1, 4, 2, 3, 5]          # intro, HS+N, MC, backtest, diff, concl
for el in ids:
    sldIdLst.remove(el)
for i in order:
    sldIdLst.append(ids[i])

for k, s in enumerate(prs.slides, 1):
    for sh in s.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() in {"01", "02", "03", "04", "05", "06", "07"} \
                and sh.top > Inches(6.9) and sh.left > Inches(11.5):
            set_text(sh, f"{k:02d}")
prs.save(DST)
print("saved", DST, "slides:", len(prs.slides))

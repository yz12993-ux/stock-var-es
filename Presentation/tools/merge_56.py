"""Merge slide 05 (Model Differences) and 06 (Conclusions) of the 6-slide deck into one slide."""
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

SRC, DST, IMG = sys.argv[1], sys.argv[2], sys.argv[3]
INK, INK2, LINE, BAND, BAR, GOLD = "24313C", "62717E", "E4E9ED", "F2F5F7", "94A0AF", "B2874D"

prs = Presentation(SRC)
s5, s6 = list(prs.slides)[4], list(prs.slides)[5]
by = lambda s, n: next(sh for sh in s.shapes if sh.name == n)


def txt(slide, x, y, w, h, runs, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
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
    return tb


def rect(slide, x, y, w, h, color):
    sh = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = RGBColor.from_string(color)
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def set_text(sh, new, size=None):
    p = sh.text_frame.paragraphs[0]
    p.runs[0].text = new
    if size:
        p.runs[0].font.size = Pt(size)
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


keep = {"TextBox 1", "TextBox 2", "TextBox 3", "TextBox 4", "Rectangle 5", "Rectangle 6",
        "TextBox 7", "TextBox 8", "Rectangle 39", "TextBox 40"}
for sh in list(s5.shapes):
    if sh.name not in keep:
        sh._element.getparent().remove(sh._element)

set_text(by(s5, "TextBox 2"), "Heidi  ·  4 min")
set_text(by(s5, "TextBox 3"), "Model Differences & Conclusions")
set_text(by(s5, "TextBox 4"), "Where do the differences come from, and when can a risk model be trusted?")
set_text(by(s5, "TextBox 7"), "Source: Parts 4–5 · analytical_verification.csv · confidence_sensitivity.csv · "
         "model_dispersion.csv · kupiec_summary.csv · exception_overlap.csv. Rounded values; no direct ES backtest.")
set_text(by(s5, "TextBox 40"), "Extreme ES is model-sensitive, and no tested model meets coverage at both levels.", size=19)

H = 15  # section heading size
# ---- left column ----
L = 0.50
txt(s5, L, 1.66, 6.4, 0.30, "01 / Computation or model specification?", size=H, bold=True)
txt(s5, L, 2.00, 6.4, 0.55, [
    [("99% ES, MC vs analytical: ", {}), ("$15", {"bold": True}), (" (Normal), ", {}), ("$27", {"bold": True}),
     (" (Student-t)", {})],
    [("Switching the fitted model: ", {}), ("≈ $1,240", {"bold": True, "color": GOLD}),
     ("  →  specification dominates.", {})]], size=13)
txt(s5, L, 2.70, 6.4, 0.30, "02 / Do rankings change across confidence levels (90%–99.5%)?", size=H, bold=True)
s5.shapes.add_picture(IMG, Inches(L + 0.05), Inches(3.03), width=Inches(6.30))
txt(s5, L, 5.74, 6.4, 0.30, "VaR rankings reverse; extreme-tail ES diverges.", size=13, bold=True)
div = rect(s5, 7.08, 1.72, 0.01, 4.50, LINE)

# ---- right column ----
R, RW = 7.30, 5.55
txt(s5, R, 1.66, RW, 0.30, "03 / Are models actually disagreeing more?", size=H, bold=True)
txt(s5, R, 1.98, RW, 0.26, "Relative dispersion = (max − min) / mean", size=12, color=INK2)
bars = [("95% VaR", 19.3), ("99% VaR", 16.5), ("95% ES", 16.2), ("99% ES", 50.9)]
for i, (lab, v) in enumerate(bars):
    y = 2.30 + i * 0.27
    txt(s5, R, y, 0.95, 0.24, lab, size=11, color=INK2, anchor=MSO_ANCHOR.MIDDLE)
    w = 3.40 * v / 50.9
    rect(s5, R + 1.0, y + 0.04, w, 0.16, GOLD if lab == "99% ES" else BAR)
    txt(s5, R + 1.08 + w, y, 0.8, 0.24, f"{v:.1f}%", size=12, bold=(lab == "99% ES"), anchor=MSO_ANCHOR.MIDDLE)

txt(s5, R, 3.50, RW, 0.30, "04 / Same coverage, same forecasts?", size=H, bold=True)
txt(s5, R, 3.83, RW, 0.55, [
    [("Historical and MC Student-t: ", {}), ("38", {"bold": True}), (" exceptions each at 99%, identical Kupiec "
                                                                     "results, but only ", {}),
     ("35 shared dates", {"bold": True}), (" (3 unique to each).", {})]], size=13)

txt(s5, R, 4.52, RW, 0.30, "Integrated findings & trade-offs", size=H, bold=True)
cx = [(R + 0.08, 1.40), (R + 1.55, 1.85), (R + 3.45, 2.10)]
rect(s5, R, 4.86, RW, 0.30, BAND)
for (x, w), t in zip(cx, ["Method", "Strength", "Limitation"]):
    txt(s5, x, 4.86, w, 0.30, t, size=12, bold=True, color=INK2, anchor=MSO_ANCHOR.MIDDLE)
rows = [("Historical", "Observed tails", "Sample dependence"),
        ("Parametric", "Simple, efficient", "Restrictive tails"),
        ("Monte Carlo", "Flexible scenarios", "Model + simulation risk")]
y = 5.17
for row in rows:
    for k, ((x, w), t) in enumerate(zip(cx, row)):
        txt(s5, x, y, w, 0.28, t, size=12, bold=(k == 0), anchor=MSO_ANCHOR.MIDDLE)
    y += 0.29
    rect(s5, R, y - 0.01, RW, 0.01, LINE)
txt(s5, R, 6.07, RW, 0.26, [[("Next: ", {"bold": True, "color": INK2}),
                             ("dynamic volatility · alternative tail distributions · broader VaR/ES validation",
                              {"color": INK2})]], size=11)

# ---- notes ----
def body(s):
    n = s.notes_slide.notes_text_frame.text.strip()
    return n.split("REFERENCE SCRIPT — adapt freely.", 1)[-1].strip()
s5.notes_slide.notes_text_frame.text = (
    "HEIDI — 4 minutes (merged Model Differences + Conclusions); reference script, adapt freely.\n\n"
    "[Model differences, ~2 min 40 sec]\n" + body(s5) + "\n\n[Validation & conclusions, ~1 min 20 sec]\n" + body(s6))

# ---- delete slide 06 ----
lst = prs.slides._sldIdLst
last = list(lst)[5]
prs.part.drop_rel(last.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"))
lst.remove(last)
prs.save(DST)
print("saved", DST, "slides:", len(prs.slides))

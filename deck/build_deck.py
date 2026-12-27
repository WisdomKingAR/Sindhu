"""Builds deck/Sindhu_Round1.pptx from the organisers' template.

Run from anywhere:  deck/.venv/Scripts/python deck/build_deck.py
(needs python-pptx)

The template's backgrounds and header bars are kept. Every figure below comes
from docs/ (mostly docs/RELATED_WORK.md and docs/02_TRD.md). Anything we do not
know yet is written as [TO FILL] so it cannot be missed.
"""
import copy
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "event" / "Webathon-3.0-PPT-Template.pptx"
OUTPUT = ROOT / "deck" / "Sindhu_Round1.pptx"

# Template colours only.
RED = RGBColor(0xE8, 0x28, 0x28)
CREAM = RGBColor(0xF5, 0xF0, 0xE8)
BROWN = RGBColor(0x46, 0x30, 0x30)
DARK = RGBColor(0x0A, 0x08, 0x08)
DARK2 = RGBColor(0x1E, 0x1A, 0x1A)
GREY = RGBColor(0xB2, 0xAA, 0xA5)

HEAD = "Oswald Bold"
MONO = "Courier New"
BODY = "Arial"


# ---------------------------------------------------------------- helpers

def shape_by_id(slide, shape_id):
    return next(s for s in slide.shapes if s.shape_id == shape_id)


def remove(slide, *shape_ids):
    for shape_id in shape_ids:
        element = shape_by_id(slide, shape_id)._element
        element.getparent().remove(element)


def set_runs(shape, *texts):
    """Replace the text of a template box, run by run, keeping its styling."""
    runs = shape.text_frame.paragraphs[0].runs
    for i, run in enumerate(runs):
        run.text = texts[i] if i < len(texts) else ""


def text(slide, x, y, w, h, lines, size=16, color=CREAM, font=BODY, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, gap=0, shape=None):
    """Add text. `lines` is a list; each item is a string or a list of
    (string, {overrides}) runs. Size never goes under 12 pt."""
    if shape is None:
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.word_wrap = True
    frame.auto_size = None
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = anchor
    for i, line in enumerate([lines] if isinstance(lines, str) else lines):
        para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        para.alignment = align
        para.space_after = Pt(gap)
        for chunk, extra in ([(line, {})] if isinstance(line, str) else line):
            run = para.add_run()
            run.text = chunk
            run.font.name = extra.get("font", font)
            run.font.size = Pt(max(12, extra.get("size", size)))
            run.font.bold = extra.get("bold", bold)
            run.font.color.rgb = extra.get("color", color)
    return shape


def box(slide, x, y, w, h, fill=DARK, line=BROWN, width=1.25, dashed=False,
        kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12):
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        shape.adjustments[0] = radius / min(w, h)
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(width)
        if dashed:
            shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    shape.shadow.inherit = False
    return shape


def chip(slide, x, y, w, label, fill=DARK2, line=BROWN, color=CREAM, size=14,
         h=0.42, dashed=False):
    shape = box(slide, x, y, w, h, fill=fill, line=line, dashed=dashed, radius=0.08)
    text(slide, 0, 0, 0, 0, label, size=size, color=color, font=MONO, bold=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, shape=shape)
    return shape


def arrow(slide, x1, y1, x2, y2, color=RED, width=2.5, dashed=False):
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                      Inches(x2), Inches(y2))
    line.line.color.rgb = color
    line.line.width = Pt(width)
    if dashed:
        line.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    head = line.line._get_or_add_ln()
    end = head.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    head.append(end)


def clone(source, target, shape_id):
    """Copy a template shape (with its pictures) onto another slide."""
    element = copy.deepcopy(shape_by_id(source, shape_id)._element)
    for node in element.iter():
        for attr in (qn("r:embed"), qn("r:link")):
            old = node.get(attr)
            if old:
                rel = source.part.rels[old]
                node.set(attr, target.part.relate_to(rel.target_part, rel.reltype))
    target.shapes._spTree.append(element)


def content_slide(prs, base, title, command):
    """A new slide with the template's background, header bar and prompt line."""
    slide = prs.slides.add_slide(base.slide_layout)
    for shape_id in (2, 4, 7, 8):  # background, header bar, event mark, prompt
        clone(base, slide, shape_id)
    header = shape_by_id(slide, 4)
    title_box = next(s for s in header.shapes if s.has_text_frame and s.text_frame.text)
    set_runs(title_box, title)
    set_runs(shape_by_id(slide, 8), "team@webathon:~$ ", command + " \u2588")
    return slide


def borders(cell, color):
    """Thin borders in a template colour; python-pptx has no API for this."""
    tcPr = cell._tc.get_or_add_tcPr()
    for i, tag in enumerate(("a:lnL", "a:lnR", "a:lnT", "a:lnB")):
        line = tcPr.makeelement(qn(tag), {"w": str(Pt(1))})
        fill = line.makeelement(qn("a:solidFill"), {})
        fill.append(fill.makeelement(qn("a:srgbClr"), {"val": str(color)}))
        line.append(fill)
        tcPr.insert(i, line)  # the schema wants borders before the cell fill


# ---------------------------------------------------------------- slides

def cover(slide):
    # Drop the template's two empty form rows and make room for the abstract.
    remove(slide, 19, 22, 25, 28)
    panel = shape_by_id(slide, 8)
    panel.height = Emu(Inches(4.4))

    def row(y, key, value, h=0.5):
        text(slide, 1.6, y, 3.4, 0.5, key, size=21, color=RED, font=MONO, bold=True)
        text(slide, 5.5, y, 13.0, h, value, size=21, font=MONO)

    row(7.35, "> team_name:", "VAST")
    row(8.0, "> project:", "Sindhu")
    row(8.65, "> problem:",
        [[("PS38: ", {}), ("[TO FILL: exact PS38 title]", {"color": RED, "bold": True})]])
    text(slide, 1.6, 9.35, 3.4, 0.5, "> abstract:", size=21, color=RED, font=MONO,
         bold=True)
    text(slide, 5.5, 9.37, 12.9, 1.3,
         "A multilingual assistant for western-India groundwater assessments and "
         "Arabian Sea Argo profiles. Designed so the model only plans the query, code "
         "fetches every number, and each data answer shows source, period and link.",
         size=18)


def team(slide):
    people = [
        ("Aaryan", "member", 22, 23, 1.72),
        ("Tejas", "team leader", 37, 38, 6.24),
        ("Shreya", "member", 52, 53, 10.76),
        ("Vaidehi", "member", 67, 68, 15.27),
    ]
    for name, role, name_id, year_id, circle_x in people:
        set_runs(shape_by_id(slide, name_id), name)
        year = shape_by_id(slide, year_id)
        set_runs(year, "[TO FILL] year")
        year.text_frame.paragraphs[0].runs[0].font.bold = True
        x = shape_by_id(slide, name_id).left / Inches(1)
        text(slide, circle_x, 5.35, 3.02, 1.0, name[0], size=60, color=DARK, font=HEAD,
             bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        chip(slide, x + 0.85, 9.45, 2.2, role,
             fill=RED if role == "team leader" else DARK2,
             line=RED if role == "team leader" else BROWN)


def technical(slide):
    # Question in.
    box(slide, 1.13, 2.75, 13.45, 0.72, fill=DARK2)
    text(slide, 1.38, 2.75, 13.0, 0.72,
         [[("ASK  ", {"font": MONO, "bold": True, "color": RED}),
           ("\u201cWhich talukas in Jalgaon district are over-exploited?\u201d", {"bold": True}),
           ("    typed text first, voice next", {"color": GREY, "size": 15})]],
         size=18, anchor=MSO_ANCHOR.MIDDLE)

    zones = [
        ("1", "Plan", "LLM",
         ["Gemini reads the question and returns a QueryPlan (JSON).",
          "It writes no SQL and no numbers."]),
        ("2", "Validate", "no model",
         ["Pydantic checks the plan against a schema.",
          "rapidfuzz matches place names: Nashik, Nasik, \u0928\u093e\u0936\u093f\u0915."]),
        ("3", "Fixed query", "no model",
         ["Parameterised SQL, written by us, runs on SQLite.",
          "Stage % is recomputed from sums."]),
        ("4", "Fill and cite", "no model",
         ["Code fills every number, place and category.",
          "Adds chart or map, source, period and link."]),
    ]
    width, gap = 3.04, 0.43
    for i, (number, name, tag, body) in enumerate(zones):
        x = 1.13 + i * (width + gap)
        llm = tag == "LLM"
        box(slide, x, 3.9, width, 3.3, line=RED if llm else BROWN, width=2 if llm else 1.25)
        text(slide, x + 0.2, 4.05, 0.5, 0.6, number, size=30, color=RED, font=HEAD, bold=True)
        chip(slide, x + width - 1.45, 4.12, 1.25, tag, fill=RED if llm else DARK,
             line=RED if llm else GREY, size=13, h=0.38)
        text(slide, x + 0.2, 4.72, width - 0.3, 0.5, name, size=22, font=HEAD, bold=True)
        text(slide, x + 0.2, 5.35, width - 0.36, 1.75, body, size=15, gap=6)
        if i:
            arrow(slide, x - gap + 0.05, 5.55, x - 0.05, 5.55)
    arrow(slide, 2.65, 3.47, 2.65, 3.9)

    # Under the zones: example plan, the refusal branch, the answer.
    box(slide, 1.13, 7.6, width, 1.5, fill=DARK2)
    text(slide, 1.28, 7.7, width - 0.2, 1.35,
         ["action: query", "domain: groundwater", "category:", "  over_exploited",
          "place: Jalgaon"], size=13, color=GREY, font=MONO)
    arrow(slide, 2.65, 7.2, 2.65, 7.6, color=GREY, width=1.5)

    x2 = 1.13 + width + gap
    box(slide, x2, 7.6, width, 1.5, fill=None, line=GREY, dashed=True)
    text(slide, x2 + 0.2, 7.65, width - 0.35, 1.4,
         [[("Clarify or refuse", {"bold": True})],
          "Two places match, or the data cannot answer."],
         size=15, anchor=MSO_ANCHOR.MIDDLE, gap=4)
    arrow(slide, x2 + width / 2, 7.2, x2 + width / 2, 7.6, color=GREY, width=1.5, dashed=True)

    x4 = 1.13 + 3 * (width + gap)
    box(slide, x4, 7.6, width, 1.5, fill=BROWN, line=None)
    text(slide, x4 + 0.2, 7.65, width - 0.35, 1.4,
         [[("Answer", {"bold": True, "size": 18})],
          "In the language asked, with \u201cshow the query\u201d."],
         size=15, anchor=MSO_ANCHOR.MIDDLE, gap=4)
    arrow(slide, x4 + width / 2, 7.2, x4 + width / 2, 7.6)

    # Data loaded before any request.
    text(slide, 1.13, 9.38, 9.0, 0.3, "LOADED BEFOREHAND, NO MODEL", size=14, color=RED,
         font=MONO, bold=True)
    x3 = 1.13 + 2 * (width + gap)
    box(slide, 1.13, 9.75, 6.0, 0.95, fill=DARK2)
    text(slide, 1.3, 9.75, 5.7, 0.95,
         ["Published INGRES report PDFs", "Groundwater tables, five western states"],
         size=15, anchor=MSO_ANCHOR.MIDDLE)
    box(slide, x3, 9.75, width, 0.95, line=RED)
    text(slide, x3, 9.75, width, 0.95, "SQLite", size=20, font=HEAD, bold=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    box(slide, x4, 9.75, width, 0.95, fill=DARK2)
    text(slide, x4 + 0.15, 9.75, width - 0.25, 0.95,
         ["Argo floats, Arabian Sea", "offshore, dated snapshot"], size=15,
         anchor=MSO_ANCHOR.MIDDLE)
    arrow(slide, 7.13, 10.22, x3, 10.22)
    arrow(slide, x4, 10.22, x3 + width, 10.22)
    arrow(slide, x3 + width / 2, 9.75, x3 + width / 2, 7.2)

    # Side panel: stack as text chips.
    box(slide, 14.95, 2.75, 3.95, 7.95)
    text(slide, 15.2, 2.92, 3.5, 0.45, "Stack, by feature", size=20, font=HEAD, bold=True)
    groups = [
        ("frontend", ["React + Vite", "Tailwind CSS", "Plotly", "Leaflet"], False),
        ("backend", ["Python", "FastAPI", "Pydantic", "rapidfuzz"], False),
        ("data", ["SQLite", "pdfplumber", "pandas", "argopy"], False),
        ("query plan", ["Gemini API"], False),
        ("next: not built", ["speech to text", "translation", "text to speech",
                             "AI4Bharat: laptop", "Bodhan AI: Kaggle"], True),
    ]
    y = 3.42
    for label, items, later in groups:
        text(slide, 15.2, y, 3.5, 0.26, label, size=13, color=RED, font=MONO, bold=True)
        y += 0.29
        wide = later or len(items) == 1
        for i, item in enumerate(items):
            col, rowno = (0, i) if wide else (i % 2, i // 2)
            chip(slide, 15.2 + col * 1.77, y + rowno * 0.40, 3.47 if wide else 1.70, item,
                 size=12, h=0.34, line=GREY if later else BROWN, dashed=later,
                 fill=DARK if later else DARK2)
        y += (len(items) if wide else (len(items) + 1) // 2) * 0.40 + 0.1
    text(slide, 1.13, 10.82, 17.7, 0.25,
         "Design shown. Built so far: data tables and a backend skeleton with tests.",
         size=13, color=GREY, font=MONO)


def difference(slide):
    cols = [("", 3.3), ("AquaRAG", 3.45), ("SeaSense", 3.45), ("FloatChat", 3.45),
            ("Sindhu (planned)", 4.1)]
    ok = "\u2713 "
    rows = [
        ("Model's job",
         "Writes SQL, then formats the reply",
         "Makes a structured query, then writes the text",
         "LLM with semantic search; a separate transformer for analysis",
         "Returns a query plan only: no SQL, no numbers"),
        ("Query checked before it runs",
         ok + "SQL validated, read-only", "not stated", "not stated",
         ok + "Plan validated, SQL is fixed"),
        ("Who does the figures",
         "SQL runs; the LLM words the reply",
         ok + "Code does the arithmetic",
         "not stated",
         ok + "Code fills every figure"),
        ("What was tested",
         "60 queries: 88.3% ran. Not the share answered correctly",
         "Faithfulness 0.667, 65% pass; hallucination 0.200. Query count not stated",
         "Accuracy claimed; test-query count and definition not found",
         "Correct plan per question, strict scoring. Not run yet"),
        ("Correct answers on a stated set",
         "not found", "not found", "not found",
         "To be reported for en, hi, mr, with failures"),
    ]
    heights = [0.62, 0.92, 0.72, 0.72, 0.98, 0.72]
    frame = slide.shapes.add_table(len(rows) + 1, len(cols), Inches(1.13), Inches(2.72),
                                   Inches(sum(w for _, w in cols)),
                                   Inches(sum(heights)))
    table = frame.table
    tblPr = table._tbl.tblPr
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    for i, (_, w) in enumerate(cols):
        table.columns[i].width = Inches(w)
    for i, h in enumerate(heights):
        table.rows[i].height = Inches(h)

    for r, values in enumerate([tuple(name for name, _ in cols)] + rows):
        for c, value in enumerate(values):
            cell = table.cell(r, c)
            ours = c == len(cols) - 1
            cell.fill.solid()
            cell.fill.fore_color.rgb = (RED if ours else BROWN) if r == 0 else \
                (BROWN if ours else (DARK2 if c == 0 else DARK))
            cell.margin_left = cell.margin_right = Inches(0.14)
            cell.margin_top = cell.margin_bottom = Inches(0.05)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            borders(cell, BROWN)
            frame_ = cell.text_frame
            frame_.word_wrap = True
            run = frame_.paragraphs[0].add_run()
            run.text = value
            run.font.name = HEAD if r == 0 else BODY
            run.font.size = Pt(20 if r == 0 else 15)
            run.font.bold = r == 0 or c == 0 or ours
            run.font.color.rgb = GREY if value in ("not stated", "not found") else CREAM

    cards = [
        ("01", "Numbers come from code",
         "The model returns a plan. Fixed, parameterised SQL fetches the rows and "
         "code writes the figures."),
        ("02", "Cited and kept apart",
         "Source, period and link on each data answer. Rows assessed on different "
         "units are not compared as equal."),
        ("03", "Test the answer, not the run",
         "15 core questions in English, Hindi and Marathi, 5 of which should refuse "
         "or clarify. Not run yet."),
    ]
    for i, (number, title, body) in enumerate(cards):
        x = 1.13 + i * 5.97
        box(slide, x, 7.7, 5.8, 1.75)
        text(slide, x + 0.22, 7.84, 0.7, 0.5, number, size=24, color=RED, font=HEAD, bold=True)
        text(slide, x + 1.0, 7.89, 4.65, 0.45, title, size=20, font=HEAD, bold=True)
        text(slide, x + 0.22, 8.47, 5.4, 0.9, body, size=15)

    box(slide, 1.13, 9.65, 17.74, 0.68, fill=DARK2, line=None)
    text(slide, 1.35, 9.65, 17.3, 0.68,
         [[("Not new, and not our claim: ", {"bold": True, "color": RED}),
           ("Argo chat, schema grounding, validated SQL, arithmetic in code, a Marathi "
            "assistant. Public chatbots for INGRES and Argo already exist.", {})]],
         size=15, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 1.13, 10.48, 17.74, 0.5,
         ["AquaRAG, ICCISD 2026, 10.1109/ICCISD69924.2026.11731876  |  SeaSense, ICDSAAI "
          "2026, 10.1109/ICDSAAI69492.2026.11505150",
          "FloatChat, ICSSS 2025, 10.1109/ICSSS66939.2025.11346110"],
         size=12, color=GREY, font=MONO)


def placeholder(slide, notes):
    box(slide, 1.13, 2.9, 17.74, 7.6, fill=DARK, line=RED, dashed=True)
    text(slide, 2.0, 2.9, 16.0, 7.6,
         [[("[TO FILL]", {"size": 44, "color": RED, "bold": True, "font": HEAD})]]
         + notes,
         size=20, color=GREY, font=MONO, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE, gap=10)


# ---------------------------------------------------------------- build

def main():
    prs = Presentation(TEMPLATE)
    slides = list(prs.slides)
    cover_slide, team_slide = slides[0], slides[1]
    cover(cover_slide)
    team(team_slide)

    placeholder(content_slide(prs, team_slide, "Problem and solution", "cat problem.md"),
                ["three cards, one user and question, flow, screenshot"])
    technical(content_slide(prs, team_slide, "Technical approach", "./trace --question"))
    difference(content_slide(prs, team_slide, "What is different", "diff papers/ sindhu/"))
    placeholder(content_slide(prs, team_slide, "Results", "cat results.log"),
                ["correct plans per language with failures, category counts,",
                 "change view, ocean profile"])
    placeholder(content_slide(prs, team_slide, "Feasibility, limits, prototype",
                              "cat limits.md"),
                ["risks, limits, next steps, recording link, references"])

    # Delete the topics, rules and startup slides (template slides 3, 4, 5).
    id_list = prs.slides._sldIdLst
    for slide_id in list(id_list)[2:5]:
        prs.part.drop_rel(slide_id.rId)
        id_list.remove(slide_id)

    prs.save(OUTPUT)
    print(f"wrote {OUTPUT} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()

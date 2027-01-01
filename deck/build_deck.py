"""Builds deck/Sindhu_Round1.pptx from the organisers' template.

Run from anywhere:  deck/.venv/Scripts/python deck/build_deck.py
(needs python-pptx, the database and deck/shots/answer.png; see deck/SOURCES.md)

The template's backgrounds and header bars are kept. Every figure below comes
from docs/ (mostly docs/RELATED_WORK.md and docs/02_TRD.md). Anything we do not
know yet is written as [TO FILL] so it cannot be missed.
"""
import copy
import sqlite3
import sys
from itertools import groupby
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "event" / "Webathon-3.0-PPT-Template.pptx"
OUTPUT = ROOT / "deck" / "Sindhu_Round1.pptx"
DATABASE = ROOT / "backend" / "data" / "sindhu.db"
SHOT = ROOT / "deck" / "shots" / "answer.png"  # made by deck/capture.py
LOGOS = ROOT / "deck" / "logos"  # Simple Icons, see deck/SOURCES.md

# The ocean averaging is the app's own code, so the slide matches the app.
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "backend"))
from app.features.ocean import charts as ocean_charts  # noqa: E402
from app.features.ocean import queries as ocean_queries  # noqa: E402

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
# Icons are letters of a font that ships with Windows; the PDF embeds them.
ICONS = "Segoe MDL2 Assets"
ICON = {
    "mic": "\ue720", "document": "\ue8a5", "globe": "\ue774", "chat": "\ue8bd",
    "warning": "\ue7ba", "check": "\ue930", "next": "\ue72a", "search": "\ue721",
    "shield": "\uea18", "code": "\ue943", "choose": "\ue9d5", "link": "\ue71b",
    "people": "\ue716", "calculator": "\ue8ef", "laptop": "\ue7f8", "flag": "\ue7c1",
}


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
         h=0.42, dashed=False, logo=None):
    shape = box(slide, x, y, w, h, fill=fill, line=line, dashed=dashed, radius=0.08)
    text(slide, 0, 0, 0, 0, label, size=size, color=color, font=MONO, bold=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, shape=shape)
    if logo:
        side = 0.25
        picture = slide.shapes.add_picture(str(LOGOS / f"{logo}.png"), Inches(x + 0.1),
                                           Inches(y + (h - side) / 2), height=Inches(side))
        picture._element.nvPicPr.cNvPr.set("descr", f"{logo} logo")
        shape.text_frame.margin_left = Inches(0.3)
    return shape


def icon(slide, name, x, y, size=22, color=RED, w=0.6, h=0.5):
    """One icon, centred in a w by h area."""
    text(slide, x, y, w, h, ICON[name], size=size, color=color, font=ICONS,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def database_shape(slide, x, y, w=0.42, h=0.5, color=CREAM):
    box(slide, x, y, w, h, fill=None, line=color, width=2, kind=MSO_SHAPE.CAN)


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

    # Our symbol (a picture of frontend/public/favicon.svg), beside the event title.
    slide.shapes.add_picture(str(LOGOS / "sindhu.png"), Inches(15.75), Inches(2.85),
                             Inches(2.7), Inches(2.7))
    row(7.35, "> team_name:", "VAST")
    row(8.0, "> project:", "Sindhu")
    row(8.65, "> problem:",
        [[("PS38: ", {}), ("Conversational AI Assistant for Unified Groundwater & Ocean Data Discovery", {"bold": True})]])
    text(slide, 1.6, 9.35, 3.4, 0.5, "> abstract:", size=21, color=RED, font=MONO,
         bold=True)
    text(slide, 5.5, 9.37, 12.9, 1.3,
         "A multilingual assistant for groundwater assessments (Maharashtra first, "
         "western India planned), sensor water levels and Arabian Sea Argo profiles. The "
         "model only plans the query, code fetches every number, and answers show sources.",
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
        set_runs(year, "2nd year")
        year.text_frame.paragraphs[0].runs[0].font.bold = True
        x = shape_by_id(slide, name_id).left / Inches(1)
        text(slide, circle_x, 5.35, 3.02, 1.0, name[0], size=60, color=DARK, font=HEAD,
             bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        chip(slide, x + 0.85, 9.45, 2.2, role,
             fill=RED if role == "team leader" else DARK2,
             line=RED if role == "team leader" else BROWN)


def technical(slide):
    # The browser: where a question starts and where the answer is shown.
    box(slide, 1.13, 2.7, 13.45, 0.8, fill=DARK2)
    icon(slide, "chat", 1.25, 2.85, size=24, color=CREAM)
    text(slide, 1.95, 2.7, 11.6, 0.8,
         [[("Browser (React)  ", {"font": HEAD, "bold": True, "size": 19}),
           ("Type a question, or speak it and check the text before sending (the server "
            "runs IndicConformer). Shows the answer, chart and source.", {})]],
         size=15, anchor=MSO_ANCHOR.MIDDLE)
    icon(slide, "mic", 13.85, 2.85, color=CREAM)

    # The server holds the three stages.
    box(slide, 1.13, 4.05, 13.45, 4.35, fill=None, line=GREY, dashed=True)
    text(slide, 5.6, 4.13, 4.6, 0.3, "SERVER: FastAPI, on one laptop", size=14,
         color=GREY, font=MONO, bold=True, align=PP_ALIGN.CENTER)
    arrow(slide, 3.45, 3.5, 3.45, 4.55)
    text(slide, 3.6, 3.62, 1.6, 0.3, "question", size=13, color=RED, font=MONO, bold=True)
    arrow(slide, 12.27, 4.55, 12.27, 3.5)
    text(slide, 9.0, 3.62, 3.12, 0.3, "answer, chart, source", size=13, color=RED,
         font=MONO, bold=True, align=PP_ALIGN.RIGHT)

    def step(x, y, w, h, lines, mark, fill=DARK2, line=BROWN, dashed=False):
        box(slide, x, y, w, h, fill=fill, line=line, dashed=dashed, radius=0.08)
        icon(slide, mark, x + 0.06, y + (h - 0.4) / 2, size=18,
             color=GREY if dashed else RED, w=0.45, h=0.4)
        text(slide, x + 0.6, y, w - 0.7, h, lines, size=13, anchor=MSO_ANCHOR.MIDDLE)

    def zone(x, w, name, tag, llm=False):
        box(slide, x, 4.55, w, 3.7, line=RED if llm else BROWN, width=2 if llm else 1.25)
        text(slide, x + 0.18, 4.68, w - 1.4, 0.4, name, size=19, font=HEAD, bold=True)
        chip(slide, x + w - 1.3, 4.66, 1.15, tag, fill=RED if llm else DARK,
             line=RED if llm else GREY, size=12, h=0.36)

    zone(1.3, 4.3, "1  Understand", "model", llm=True)
    step(1.45, 5.15, 4.0, 0.66,
         ["Code first: places, dates, greetings. Water depth and estimates need no model"], "search")
    step(1.45, 5.89, 4.0, 0.8,
         [[("Model picks from fixed options", {"bold": True})],
          "Gemini (hosted); our Qwen3-0.6B: off"], "choose", fill=BROWN, line=RED)
    step(1.45, 6.77, 4.0, 0.56, ["Pydantic checks the query plan"], "shield")
    step(1.45, 7.41, 4.0, 0.7, ["Unclear or not held: ask again or refuse"],
         "warning", fill=DARK, line=GREY, dashed=True)

    zone(6.25, 3.25, "2  Fetch", "no model")
    for i, (label, mark) in enumerate((("Groundwater assessments", "document"),
                                       ("Sensor levels and estimates", "calculator"),
                                       ("Arabian Sea Argo", "globe"))):
        step(6.37, 5.15 + i * 0.74, 3.01, 0.66, [label], mark)
    text(slide, 6.45, 7.45, 2.9, 0.65,
         "Fixed, parameterised SQL. Stage % recomputed from sums.", size=13, color=GREY)

    zone(10.15, 4.25, "3  Answer", "by code")
    step(10.3, 5.15, 3.95, 0.8,
         ["Ready sentence in English, Hindi or Marathi; code fills the figures"],
         "calculator")
    step(10.3, 6.03, 3.95, 0.66, ["Chart or table, CSV download"], "choose")
    step(10.3, 6.77, 3.95, 0.66, ["Source, period, link and the query"], "document")
    step(10.3, 7.51, 3.95, 0.6, ["Other languages: IndicTrans2, beta"], "globe",
         fill=DARK, line=GREY, dashed=True)

    arrow(slide, 5.62, 6.29, 6.23, 6.29)
    text(slide, 5.62, 5.95, 0.6, 0.3, "plan", size=12, color=RED, font=MONO, bold=True,
         align=PP_ALIGN.CENTER)
    arrow(slide, 9.52, 6.29, 10.13, 6.29)
    text(slide, 9.52, 5.95, 0.6, 0.3, "rows", size=12, color=RED, font=MONO, bold=True,
         align=PP_ALIGN.CENTER)

    # Data loaded before any request.
    text(slide, 1.13, 8.57, 5.0, 0.3, "LOADED BEFOREHAND, NO MODEL", size=14, color=RED,
         font=MONO, bold=True)
    box(slide, 1.13, 8.95, 3.55, 1.65, fill=DARK2)
    text(slide, 1.3, 8.95, 3.3, 1.65,
         ["GSDA and CGWB report PDFs", "Water sensors, weekly",
          "Argo floats, weekly", "Past data, for estimates"],
         size=13, anchor=MSO_ANCHOR.MIDDLE, gap=3)
    box(slide, 5.15, 8.95, 2.2, 1.65, fill=DARK2)
    text(slide, 5.25, 8.95, 2.0, 1.65, ["Loading scripts", "check the data first"],
         size=14, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, gap=5)
    box(slide, 7.8, 8.95, 1.7, 1.65, line=RED, width=2)
    database_shape(slide, 8.4, 9.15, w=0.5, h=0.62)
    text(slide, 7.8, 9.9, 1.7, 0.45, "SQLite", size=19, font=HEAD, bold=True,
         align=PP_ALIGN.CENTER)
    arrow(slide, 4.68, 9.77, 5.15, 9.77)
    arrow(slide, 7.35, 9.77, 7.8, 9.77)
    arrow(slide, 8.65, 8.95, 8.65, 8.25)
    box(slide, 10.15, 8.95, 4.43, 1.65, line=RED, fill=DARK)
    icon(slide, "shield", 10.25, 9.52, size=30, w=0.65)
    text(slide, 11.05, 8.95, 3.4, 1.65,
         [[("The model reads the question. It never writes SQL or a number.",
            {"bold": True})]], size=15, anchor=MSO_ANCHOR.MIDDLE)

    # Side panel: stack as text chips.
    box(slide, 14.95, 2.75, 3.95, 7.95)
    text(slide, 15.2, 2.92, 3.5, 0.45, "Stack, by feature", size=20, font=HEAD, bold=True)
    groups = [
        ("frontend", ["React", "Vite", "Tailwind", "Plotly"], False),
        ("backend", ["Python", "FastAPI", "Pydantic", "rapidfuzz"], False),
        ("data", ["SQLite", "SQLAlchemy", "pandas", "argopy"], False),
        ("query plan", ["gemini-decision-2", "Qwen3-0.6B: trained, off"], False),
        ("speech, language", ["IndicConformer: voice", "IndicTrans2: beta",
                              "Bodhan: tried on Kaggle"], False),
    ]
    logos = {
        "React": "react", "Vite": "vite", "Tailwind": "tailwindcss", "Plotly": "plotly",
        "Python": "python", "FastAPI": "fastapi", "Pydantic": "pydantic",
        "SQLite": "sqlite", "SQLAlchemy": "sqlalchemy", "pandas": "pandas",
        "gemini-decision-2": "googlegemini", "IndicConformer: voice": "huggingface",
        "IndicTrans2: beta": "huggingface", "Bodhan: tried on Kaggle": "kaggle",
        "Qwen3-0.6B: trained, off": "huggingface",
    }
    y = 3.42
    for label, items, later in groups:
        text(slide, 15.2, y, 3.5, 0.26, label, size=13, color=RED, font=MONO, bold=True)
        y += 0.29
        wide = later or len(items) == 1 or label in ("query plan", "speech, language")
        for i, item in enumerate(items):
            col, rowno = (0, i) if wide else (i % 2, i // 2)
            chip(slide, 15.2 + col * 1.77, y + rowno * 0.40, 3.47 if wide else 1.70, item,
                 size=12, h=0.34, line=GREY if later else BROWN, dashed=later,
                 fill=DARK if later else DARK2, logo=logos.get(item))
        y += (len(items) if wide else (len(items) + 1) // 2) * 0.40 + 0.1
    text(slide, 1.13, 10.82, 17.7, 0.25,
         "Built: web app, API, planner, answers, water levels, two estimates, CSV download, "
         "explanations, Hindi voice input (Marathi untested), beta translation.",
         size=13, color=GREY, font=MONO)


def difference(slide):
    cols = [("", 3.3), ("AquaRAG [1]", 3.45), ("SeaSense [2]", 3.45), ("FloatChat [3]", 3.45),
            ("Sindhu (prototype)", 4.1)]
    ok = "\u2713 "
    rows = [
        ("Model's job",
         "Writes SQL, then formats the reply",
         "Makes a structured query, then writes the text",
         "LLM turns the question into a retrieval command, with semantic search",
         "Picks from fixed options; code finds places and dates. No SQL, no numbers"),
        ("Query checked before it runs",
         ok + "SQL validated, read-only", "not stated", "not stated",
         ok + "Plan validated, SQL is fixed"),
        ("Who does the figures",
         "SQL runs; the LLM words the reply",
         ok + "Code does the arithmetic",
         "A separate transformer computes the analysis results",
         ok + "Code fills every figure"),
        ("What was tested",
         "60 queries: 88.3% ran. Not the share answered correctly",
         "Faithfulness 0.667, 65% pass; hallucination 0.200. Query count not stated",
         "Accuracy claimed; test-query count and definition not found",
         "Correct plan, of 100 each: English 89, Hindi 88, Marathi 85. One run"),
        ("Correct answers on a stated set",
         "not found", "not found", "not found",
         "Not yet: plans are scored, answer values are not"),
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

    # Beside the title, which ends a little before the middle of the slide.
    text(slide, 8.4, 1.45, 10.47, 0.9,
         [[("USP: ", {"bold": True, "color": RED}),
           ("no model writes a data figure. Plans are checked, code computes, every "
            "data answer shows its source.", {})]],
         size=18, anchor=MSO_ANCHOR.MIDDLE)

    cards = [
        ("01", "Numbers come from code",
         "The model returns a plan. Fixed, parameterised SQL fetches the rows and "
         "code writes the figures."),
        ("02", "Cited and kept apart",
         "Source, period and link on each data answer. Rows assessed on different "
         "units are not compared as equal."),
        ("03", "Scored strictly, limits shown",
         "Every plan field must match. 20 of each 100 questions should be refused "
         "or asked back. Wording not yet checked by a speaker."),
    ]
    for i, (number, title, body) in enumerate(cards):
        x = 1.13 + i * 5.97
        box(slide, x, 7.7, 5.8, 1.75)
        text(slide, x + 0.22, 7.84, 0.7, 0.5, number, size=24, color=RED, font=HEAD, bold=True)
        text(slide, x + 1.0, 7.89, 4.65, 0.45, title, size=20, font=HEAD, bold=True)
        icon(slide, ("calculator", "link", "shield")[i], x + 5.05, 7.86)
        text(slide, x + 0.22, 8.47, 5.4, 0.9, body, size=15)

    box(slide, 1.13, 9.65, 17.74, 0.68, fill=DARK2, line=None)
    text(slide, 1.35, 9.65, 17.3, 0.68,
         [[("Not new, and not our claim: ", {"bold": True, "color": RED}),
           ("Argo chat, schema grounding, validated SQL, arithmetic in code, a Marathi "
            "assistant. Public chatbots for INGRES and Argo already exist.", {})]],
         size=15, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 1.13, 10.48, 17.74, 0.3,
         "\u201cnot stated\u201d / \u201cnot found\u201d: we did not find it in the paper. "
         "References on the last slide.", size=12, color=GREY, font=MONO)


def problem(slide):
    cards = [
        ("The problem", BROWN,
         ["1  Groundwater figures sit in long report PDFs.",
          "2  Ocean profiles need NetCDF tools.",
          "3  A chat model on its own can invent a figure."]),
        ("Who asks what", BROWN,
         ["A district planner (a target user, not a confirmed customer):",
          [("\u201cWhich talukas in Jalgaon district are over-exploited?\u201d",
            {"bold": True})],
          "Answers come in English, Hindi or Marathi. Gujarati, Kannada, Konkani "
          "and Malayalam: beta, some answers only."]),
        ("Sindhu answers", RED,
         ["1  Ask in plain words; get a plain answer and a chart.",
          "2  The same box answers sea temperature and salinity.",
          "3  Code fills every number and shows the source.",
          "4  One question instead of searching long report PDFs."]),
    ]
    for i, (title, edge, body) in enumerate(cards):
        y = 2.75 + i * 2.33
        box(slide, 1.13, y, 7.0, 2.15, line=edge, width=2 if edge == RED else 1.25)
        text(slide, 1.38, y + 0.16, 6.5, 0.45, title, size=22, font=HEAD, bold=True,
             color=RED)
        icon(slide, ("warning", "people", "check")[i], 7.3, y + 0.12)
        text(slide, 1.38, y + 0.75, 6.6, 1.3, body, size=16, gap=5)

    # Real screenshot, 2360 x 1520.
    width = 10.45
    height = width * 1520 / 2360
    picture = slide.shapes.add_picture(str(SHOT), Inches(8.42), Inches(2.75),
                                       Inches(width), Inches(height))
    picture.line.color.rgb = BROWN
    picture.line.width = Pt(1.5)
    picture._element.nvPicPr.cNvPr.set(
        "descr", "The Sindhu web app answering which talukas in Jalgaon district are "
        "over-exploited: Raver and Yawal, with a bar chart and the source.")
    text(slide, 8.42, 2.75 + height + 0.08, width, 0.25,
         "Real answer from the running prototype, 28 Dec 2026.", size=12, color=GREY,
         font=MONO)

    steps = ["Ask", "Model picks a plan", "Code runs fixed SQL", "Answer and source"]
    w, gap = 3.98, 0.607
    for i, label in enumerate(steps):
        x = 1.13 + i * (w + gap)
        chip(slide, x, 10.05, w, label, size=15, h=0.6,
             line=RED if i == 1 else BROWN)
        if i:
            arrow(slide, x - gap + 0.07, 10.35, x - 0.07, 10.35)


# ---------------------------------------------------------------- results data

def database():
    return sqlite3.connect(f"file:{DATABASE.as_posix()}?mode=ro", uri=True)


def category_counts(connection, year=2024):
    rows = dict(connection.execute(
        "SELECT category, COUNT(*) FROM gw_assessment WHERE assessment_year = ? "
        "GROUP BY category", (year,)))
    names = [("safe", "Safe"), ("semi_critical", "Semi-critical"),
             ("critical", "Critical"), ("over_exploited", "Over-exploited"),
             ("saline", "Saline")]
    return [(label, rows.get(key, 0)) for key, label in names]


def category_changes(connection):
    """(talukas compared, [(from, to, count)]) for rows assessed the same way."""
    rows = connection.execute(
        "SELECT a.category, b.category FROM gw_assessment a "
        "JOIN gw_assessment b ON a.unit_id = b.unit_id "
        "WHERE a.assessment_year = 2024 AND b.assessment_year = 2025 "
        "AND a.assessed_as = b.assessed_as").fetchall()
    moved = sorted((a, b) for a, b in rows if a != b)
    return len(rows), [(a, b, len(list(g))) for (a, b), g in groupby(moved)]


def temperature_profile(connection, year=2025):
    """[(pressure, mean, n)], profiles used, floats used."""
    params = {"basin": "Arabian Sea", "start": f"{year}-01-01",
              "end": f"{year + 1}-01-01", "metric": "temp_c",
              "max_pres": ocean_charts.STANDARD_LEVELS[-1] + ocean_charts.MAX_GAP_DBAR,
              "bad_salinity_wmo": "2902203"}
    rows = ocean_queries.fetch(connection, ocean_queries.LEVELS, params)
    points, profiles, floats = ocean_charts.average_profile(rows)
    return points, len(profiles), len(floats)


def style_chart(chart, size=14):
    chart.has_legend = False
    chart.has_title = False
    chart.font.size = Pt(size)
    chart.font.name = BODY
    chart.font.color.rgb = CREAM


def bar_chart(slide, x, y, w, h, pairs):
    data = CategoryChartData()
    data.categories = [label for label, _ in pairs]
    data.add_series("talukas", [value for _, value in pairs])
    chart = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(x), Inches(y),
                                   Inches(w), Inches(h), data).chart
    style_chart(chart)
    plot = chart.plots[0]
    plot.gap_width = 60
    plot.vary_by_categories = False
    plot.has_data_labels = True
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    fill = chart.series[0].format.fill
    fill.solid()
    fill.fore_color.rgb = RED
    chart.series[0].invert_if_negative = False
    chart.category_axis.reverse_order = True
    chart.category_axis.format.line.color.rgb = GREY
    axis = chart.value_axis
    axis.visible = False
    axis.has_major_gridlines = False
    axis.minimum_scale = 0
    axis.maximum_scale = max(v for _, v in pairs) * 1.22  # room for the labels


def profile_chart(slide, x, y, w, h, points):
    data = XyChartData()
    series = data.add_series("mean temperature")
    for pressure, value, _ in points:
        series.add_data_point(value, pressure)
    chart = slide.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES, Inches(x), Inches(y),
                                   Inches(w), Inches(h), data).chart
    style_chart(chart, 13)
    line = chart.series[0]
    line.smooth = False
    line.format.line.color.rgb = RED
    line.format.line.width = Pt(2.25)
    line.marker.style = 8  # circle
    line.marker.size = 7
    line.marker.format.fill.solid()
    line.marker.format.fill.fore_color.rgb = RED
    line.marker.format.line.color.rgb = RED
    across, down = chart.category_axis, chart.value_axis  # XY: x, then y
    down.reverse_order = True  # surface at the top
    down.minimum_scale, down.maximum_scale, down.major_unit = 0, 500, 100
    across.minimum_scale, across.maximum_scale, across.major_unit = 10, 30, 5
    for axis, title in ((down, "pressure (dbar)"), (across, "temperature (\u00b0C)")):
        axis.has_major_gridlines = True
        axis.major_gridlines.format.line.color.rgb = BROWN
        axis.format.line.color.rgb = GREY
        axis.has_title = True
        frame = axis.axis_title.text_frame
        frame.text = title
        run = frame.paragraphs[0].runs[0]
        run.font.size, run.font.bold = Pt(13), False
        run.font.color.rgb = GREY


def results(slide):
    with database() as connection:
        counts = category_counts(connection)
        compared, changes = category_changes(connection)
        points, n_profiles, n_floats = temperature_profile(connection)

    # Planner score (one run of tests/exam_questions.jsonl, 29 Dec 2026).
    box(slide, 1.13, 2.75, 5.2, 7.9, line=RED, width=2)
    text(slide, 1.38, 2.92, 4.8, 0.45, "Query planner", size=22, font=HEAD, bold=True)
    text(slide, 1.38, 3.45, 4.8, 1.15, "89 / 100", size=66, font=HEAD, bold=True,
         color=RED)
    text(slide, 1.38, 4.7, 4.75, 0.7,
         "English test questions gave the correct plan. 100 per language, 29 Dec.", size=16)
    # Hosted model beside our own trained Qwen3-0.6B (same questions, one run each).
    for x, label in ((3.02, "hosted"), (4.6, "ours, laptop")):
        text(slide, x, 5.5, 1.48, 0.3, label, size=12, color=GREY, font=MONO)
    rows = [("English", "89", "81"), ("Hindi *", "88", "76"), ("Marathi *", "85", "69")]
    for i, (language, hosted, ours) in enumerate(rows):
        y = 5.85 + i * 0.5
        chip(slide, 1.38, y, 1.56, language, size=13, h=0.42)
        chip(slide, 3.02, y, 1.48, hosted, size=14, h=0.42, color=CREAM)
        chip(slide, 4.6, y, 1.48, ours, size=14, h=0.42, dashed=True, color=CREAM)
    text(slide, 1.38, 7.45, 4.75, 3.1,
         [[("Ours: ", {"bold": True, "color": RED}),
           ("Qwen3-0.6B trained by us.", {})],
          "Refusals: hosted answered none it should refuse; ours answered 5 of 48.",
          "27 of the hosted model\u2019s 38 misses still show the same words and figures.",
          "Plans are scored, not the figures. * Not yet checked by a speaker."],
         size=14, gap=8)

    panels = [6.55, 10.69, 14.83]
    width = 4.04
    titles = [
        ("Talukas by category", "Maharashtra, 2024 assessment"),
        ("Category changes", "2024 to 2025 assessment"),
        ("Sea temperature by depth", "Arabian Sea, mean for 2025"),
    ]
    for x, (title, sub) in zip(panels, titles):
        box(slide, x, 2.75, width, 7.9)
        text(slide, x + 0.2, 2.92, width - 0.3, 0.45, title, size=20, font=HEAD,
             bold=True)
        text(slide, x + 0.2, 3.42, width - 0.3, 0.3, sub, size=13, color=GREY,
             font=MONO)

    bar_chart(slide, panels[0] + 0.05, 3.85, width - 0.1, 5.2, counts)
    text(slide, panels[0] + 0.2, 9.25, width - 0.4, 1.25,
         f"{sum(v for _, v in counts)} talukas. Every unit is counted; Maharashtra "
         "assesses by watershed and shares it out to talukas.", size=13, color=GREY)

    short = {"safe": "Safe", "semi_critical": "Semi-crit.", "critical": "Critical",
             "over_exploited": "Over-expl."}
    moved = sum(n for *_, n in changes)
    text(slide, panels[1] + 0.2, 3.9, width - 0.4, 0.75,
         [[(f"{moved} of {compared}", {"font": HEAD, "bold": True, "size": 34,
                                       "color": RED}),
           ("  changed", {"size": 16})]], size=16)
    bar_chart(slide, panels[1] + 0.05, 4.75, width - 0.1, 4.3,
              [(f"{short[a]} \u2192 {short[b]}", n) for a, b, n in changes])
    text(slide, panels[1] + 0.2, 9.25, width - 0.4, 1.25,
         f"Only the {compared} talukas assessed the same way in both years. A change "
         "can come from method or boundary revisions.", size=13, color=GREY)

    profile_chart(slide, panels[2] + 0.05, 3.85, width - 0.1, 5.3, points)
    text(slide, panels[2] + 0.2, 9.25, width - 0.4, 1.25,
         f"{points[0][1]:.2f} \u00b0C at {points[0][0]} dbar, {points[-1][1]:.2f} "
         f"\u00b0C at {points[-1][0]} dbar (dbar \u2248 depth in metres). "
         f"{n_profiles:,} profiles, {n_floats} floats, all offshore.", size=13, color=GREY)

    text(slide, 1.13, 10.78, 17.7, 0.25,
         "Charts drawn from the app's database: GSDA and CGWB reports [4]-[6], Argo [7].",
         size=12, color=GREY, font=MONO)


def feasibility(slide):
    columns = [
        ("Works today", BROWN,
         ["Web app and API run on one laptop.",
          "SQLite file; no GPU needed for planning.",
          "Hindi voice input; Marathi untested.",
          "Sensor and ocean data refresh weekly, with checks.",
          "Plain-word explanations; CSV download.",
          "Tested estimates: sea and water depth.",
          "Planner is hosted; ours is still behind."]),
        ("Limits and risks", RED,
         ["Assessments are yearly. Maharashtra only.",
          "No village levels; sensor readings are not live.",
          "In past tests, estimates missed by 0.26 \u00b0C (sea) and 1.04 m (water).",
          "No INGRES integration. We read report PDFs.",
          "No link shown between ocean and groundwater.",
          "Free tier: Google may use question text."]),
        ("Next steps", BROWN,
         ["Check Hindi and Marathi with speakers.",
          "Check answer values against the sources.",
          "Make our own planner good enough to replace the hosted one.",
          "Load Goa, Karnataka, Gujarat and Kerala."]),
    ]
    for i, (title, edge, items) in enumerate(columns):
        x = 1.13 + i * 5.97
        box(slide, x, 2.75, 5.8, 3.85, line=edge, width=2 if edge == RED else 1.25)
        text(slide, x + 0.25, 2.9, 5.3, 0.45, title, size=22, font=HEAD, bold=True,
             color=RED)
        icon(slide, ("laptop", "warning", "flag")[i], x + 5.0, 2.9, size=26)
        text(slide, x + 0.25, 3.5, 5.35, 3.05, items, size=17, gap=6)

    box(slide, 1.13, 6.8, 17.74, 0.78, fill=BROWN, line=None)
    repo = "https://github.com/WisdomKingAR/Sindhu"
    video = "https://drive.google.com/file/d/1B6fJECWVpzEIjlEYcSECIW-b0zVrxAXY/view"
    text(slide, 1.38, 6.8, 2.0, 0.78, "Prototype", size=20, font=HEAD, bold=True,
         anchor=MSO_ANCHOR.MIDDLE)
    # The link sits on the box, not the words: linked words take the theme's dark blue.
    for x, w, label, url in ((3.45, 5.0, "code", repo),
                             (8.75, 9.1, "video", video + "?usp=sharing")):
        shown = url.removeprefix("https://").removesuffix("?usp=sharing")
        link = text(slide, x, 6.8, w, 0.78,
                    [[(label + " ", {"color": GREY}),
                      (shown, {"font": MONO, "bold": True})]],
                    size=13, anchor=MSO_ANCHOR.MIDDLE)
        link.click_action.hyperlink.address = url
    icon(slide, "link", 18.0, 6.94, color=CREAM)

    text(slide, 1.13, 7.75, 5.0, 0.3, "REFERENCES", size=14, color=RED, font=MONO,
         bold=True)
    refs = [
        "[1] S. Kulkarni, P. Mohite, S. Mali, and S. Pawar, \u201cAquaRAG: A "
        "schema-grounded conversational system for oceanographic float data "
        "analysis,\u201d in Proc. ICCISD, 2026, doi: 10.1109/ICCISD69924.2026.11731876.",
        "[2] N. Baskaran, Srinithi S, and Samyuktha V, \u201cSeaSense: An AI-powered "
        "conversational interface for oceanographic data analysis using retrieval "
        "augmented generation architecture,\u201d in Proc. ICDSAAI, 2026, doi: "
        "10.1109/ICDSAAI69492.2026.11505150.",
        "[3] S. Raja, D. Deepak, A. P. Janani, and R. Nithish, \u201cFloatChat: "
        "AI-powered conversational interface for ocean data discovery and "
        "visualization,\u201d in Proc. 10th IEEE ICSSS, 2025, doi: "
        "10.1109/ICSSS66939.2025.11346110.",
        "[4] GSDA Maharashtra, \u201cGround Water Resource Estimation State Report "
        "2022-23.\u201d [Online]. Available: https://gsda.maharashtra.gov.in/wp-content/"
        "uploads/2025/02/GWRE-State-Report-2022-23_compressed.pdf",
        "[5] GSDA Maharashtra, \u201cMaharashtra GWRE 2024.\u201d [Online]. Available: "
        "https://gsda.maharashtra.gov.in/wp-content/uploads/2025/11/"
        "Maharashtra-GWRE-2024.pdf",
        "[6] CGWB, \u201cDynamic ground water resources of Maharashtra State, 2025.\u201d "
        "[Online]. Available: https://cgwb.gov.in/cgwbpnm/download/2114",
        "[7] Argo, \u201cArgo float data and metadata from the Global Data Assembly "
        "Centre,\u201d SEANOE, doi: 10.17882/42182.",
    ]
    text(slide, 1.13, 8.12, 17.74, 2.85, refs, size=12, color=GREY, gap=3)


# ---------------------------------------------------------------- build

def solid_background(slide):
    """Make the template's background picture the slide's own background too.

    The template draws it as a picture filling a shape, which some viewers skip,
    leaving cream text on white."""
    group = shape_by_id(slide, 2)
    blip = group._element.findall(".//" + qn("a:blip"))[0]
    image = slide.part.rels[blip.get(qn("r:embed"))].target_part
    bg = parse_xml(
        f'<p:bg {nsdecls("p", "a", "r")}><p:bgPr><a:blipFill><a:blip r:embed="'
        f'{slide.part.relate_to(image, RT.IMAGE)}"/><a:stretch><a:fillRect/></a:stretch>'
        "</a:blipFill><a:effectLst/></p:bgPr></p:bg>")
    slide.element.cSld.insert(0, bg)

def main():
    prs = Presentation(TEMPLATE)
    slides = list(prs.slides)
    cover_slide, team_slide = slides[0], slides[1]
    cover(cover_slide)
    team(team_slide)

    problem(content_slide(prs, team_slide, "Problem and solution", "cat problem.md"))
    technical(content_slide(prs, team_slide, "Technical approach", "cat architecture.md"))
    difference(content_slide(prs, team_slide, "What is different", "diff papers/ sindhu/"))
    results(content_slide(prs, team_slide, "Results", "cat results.log"))
    feasibility(content_slide(prs, team_slide, "Feasibility, limits, prototype",
                              "cat limits.md"))

    # Delete the topics, rules and startup slides (template slides 3, 4, 5).
    id_list = prs.slides._sldIdLst
    for slide_id in list(id_list)[2:5]:
        prs.part.drop_rel(slide_id.rId)
        id_list.remove(slide_id)

    for slide in prs.slides:
        solid_background(slide)
    prs.save(OUTPUT)
    print(f"wrote {OUTPUT} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()

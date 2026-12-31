"""Write the demo video composition (brag-output/composition) from the captured screens.

Run deck/capture_video.py first, then:  python deck/build_video.py --voice path/to/hindi.wav
Then inside brag-output/composition:    npx hyperframes@0.10.80 check   (and render)
Every app screen in the video is a real screenshot. Typing, cursor and camera moves are animation.
"""
import argparse
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "brag-output" / "composition"
SHOTS = ROOT / "brag-output" / "assets"
FONTS = ROOT / "frontend" / "node_modules" / "@fontsource"
BRAG = Path.home() / ".claude" / "skills" / "brag" / "assets"
MUSIC = "happy-beats-business-moves-vol-12-by-ende-dot-app.mp3"
TOTAL = 138.3

# The app window on the 1920x1080 canvas, and how screenshot pixels map into it.
WIN_X, WIN_Y, WIN_W, WIN_H = 192, 184, 1536, 864
K = WIN_W / 2400  # screenshots are 2400 wide
CSS = 2 * K  # one CSS pixel of the app, in window pixels

record = json.loads((SHOTS / "shots.json").read_text(encoding="utf-8"))
scenes: list[str] = []
tweens: list[str] = []
sounds: list[tuple[float, str, float]] = []
used: set[str] = set()


def t(value: float) -> str:
    return f"{value:.2f}"


def img(name: str, ident: str = "", style: str = "") -> str:
    used.add(name)
    return f'<img {f"id={ident!r}" if ident else ""} src="assets/shots/{name}.png" style="{style}" alt="">'


def sound(at: float, file: str, volume: float = 0.6) -> None:
    sounds.append((at, file, volume))


def scene(ident: str, start: float, end: float, inner: str, enter: str) -> None:
    """One full-frame scene. It stays 0.7 s past its end so the next can move in over it."""
    z = len(scenes) + 1
    length = min(end + 0.7, TOTAL) - start
    scenes.append(
        f'<div id="{ident}" class="clip scene" data-start="{t(start)}" data-duration="{t(length)}" '
        f'data-track-index="{z % 2 + 1}" style="z-index:{z}"><div id="{ident}-in" class="stage">{inner}</div></div>')
    moves = {
        "fade": ("opacity:0", "opacity:1"),
        "left": ("x:1920", "x:0"),
        "up": ("y:1080", "y:0"),
        "zoom": ("opacity:0,scale:1.18", "opacity:1,scale:1"),
        "iris": ("clipPath:'circle(0% at 50% 50%)'", "clipPath:'circle(80% at 50% 50%)'"),
        "wipe": ("clipPath:'inset(0% 100% 0% 0%)'", "clipPath:'inset(0% 0% 0% 0%)'"),
    }
    a, b = moves[enter]
    tweens.append(f"tl.fromTo('#{ident}-in',{{{a}}},{{{b},duration:0.65,ease:'power3.inOut',immediateRender:false}},{t(start)});")


def head(ident: str, kicker: str, caption: str, at: float) -> str:
    tweens.append(f"tl.fromTo('#{ident}-k',{{opacity:0,y:18}},{{opacity:1,y:0,duration:0.5,ease:'power3.out'}},{t(at + 0.35)});")
    tweens.append(f"tl.fromTo('#{ident}-c',{{opacity:0,y:28}},{{opacity:1,y:0,duration:0.6,ease:'power3.out'}},{t(at + 0.5)});")
    return (f'<div class="head"><div id="{ident}-k" class="kicker">{html.escape(kicker)}</div>'
            f'<div id="{ident}-c" class="caption">{html.escape(caption)}</div></div>')


def camera(ident: str, at: float, box: tuple[float, float, float] | None, length: float = 1.1) -> None:
    """Zoom the window to a region (x, y, width) given in screenshot pixels, or back to all of it."""
    scale, x, y = 1.0, 0.0, 0.0
    if box:
        left, top, width = box
        scale = 2400 / width
        x, y = -left * K * scale, -top * K * scale
    tweens.append(f"tl.to('#{ident}-cam',{{scale:{scale:.3f},x:{x:.1f},y:{y:.1f},duration:{length},ease:'power2.inOut'}},{t(at)});")


def typing(ident: str, shot: str, at: float, length: float) -> str:
    """The real "question typed" screen, with its text uncovered left to right, line by line."""
    b = record[shot]["composer"]
    x, y, w = (b["x"] + 4) * CSS, (b["y"] + 7) * CSS, (b["width"] - 8) * CSS
    lines = 2 if len(record[shot]["question"]) > 36 else 1
    covers = ""
    for n in range(lines):
        covers += (f'<div id="{ident}-l{n}" class="cover" style="left:{x:.0f}px;top:{y + n * 24 * CSS:.0f}px;'
                   f'width:{w:.0f}px;height:{24 * CSS:.0f}px"></div>')
        tweens.append(f"tl.fromTo('#{ident}-l{n}',{{scaleX:1}},{{scaleX:0,duration:{length / lines:.2f},"
                      f"ease:'steps(22)',transformOrigin:'100% 50%'}},{t(at + n * length / lines)});")
    for i in range(int(length / 0.14)):
        sound(at + i * 0.14, f"keyboard/keypress-{(i * 7) % 32 + 1:03d}.wav", 0.35)
    return covers


def cursor(ident: str, shot: str, at: float) -> str:
    """A pointer that travels to the Send button and clicks."""
    b = record[shot]["composer"]
    x, y = (b["x"] + b["width"] + 48) * CSS, (b["y"] + b["height"] / 2 + 8) * CSS
    tweens.append(f"tl.fromTo('#{ident}-p',{{opacity:0,x:{x + 320:.0f},y:{y - 240:.0f}}},{{opacity:1,x:{x:.0f},y:{y:.0f},duration:0.7,ease:'power2.inOut'}},{t(at)});")
    tweens.append(f"tl.to('#{ident}-p',{{scale:0.8,duration:0.1,yoyo:true,repeat:1}},{t(at + 0.75)});")
    tweens.append(f"tl.to('#{ident}-p',{{opacity:0,duration:0.2}},{t(at + 1.05)});")
    sound(at + 0.75, "ui/mouseclick1.ogg", 0.7)
    return (f'<svg id="{ident}-p" class="pointer" viewBox="0 0 24 24"><path d="M4 2l15 12-7 1 4 7-3 1-4-7-5 4z" '
            'fill="#fff" stroke="#10262e" stroke-width="1.5"/></svg>')


def reveal(element: str, at: float, file: str = "interface/drop_001.ogg") -> None:
    tweens.append(f"tl.fromTo('#{element}',{{opacity:0}},{{opacity:1,duration:0.4,ease:'power1.out'}},{t(at)});")
    sound(at, file, 0.55)


def window(ident: str, inner: str) -> str:
    return f'<div class="window" data-layout-allow-overflow><div id="{ident}-cam" class="cam" data-layout-allow-overflow>{inner}</div></div>'


def ask_scene(ident: str, start: float, end: float, shot: str, kicker: str, caption: str,
              enter: str, zooms: list[tuple[float, tuple | None]], typed: float = 1.6) -> None:
    """The usual beat: type a question, press Send, the real answer appears, the camera reads it."""
    sent = start + 0.8 + typed
    inner = (img(f"{shot}_ask") + typing(ident, shot, start + 0.8, typed)
             + f'<div id="{ident}-a" class="layer">{img(shot)}</div>' + cursor(ident, shot, sent - 0.2))
    scene(ident, start, end, head(ident, kicker, caption, start) + window(ident, inner), enter)
    reveal(f"{ident}-a", sent + 0.75)
    for offset, box in zooms:
        camera(ident, start + offset, box)


def card_scene(ident: str, start: float, end: float, body: str, enter: str) -> None:
    scene(ident, start, end, f'<div class="card">{body}</div>', enter)


def rise(element: str, at: float, distance: int = 40) -> None:
    tweens.append(f"tl.fromTo('#{element}',{{opacity:0,y:{distance}}},{{opacity:1,y:0,duration:0.65,ease:'power3.out'}},{t(at)});")


# Screenshot regions, in screenshot pixels (2400 x 1350): left, top, width.
ANSWER = (0, 150, 1400)
CHART = (960, 190, 1440)
CARD = (960, 160, 1440)


def mark(ident: str, at: float, size: int) -> str:
    """The Sindhu symbol: the strands flow in, then the dot drops into place."""
    svg = (ROOT / "frontend" / "public" / "favicon.svg").read_text(encoding="utf-8")
    svg = svg.replace("<svg ", f'<svg id="{ident}" width="{size}" height="{size}" ', 1)
    tweens.append(f"tl.fromTo('#{ident}',{{scale:0.7,opacity:0}},{{scale:1,opacity:1,duration:0.6,ease:'back.out(1.6)'}},{t(at)});")
    tweens.append(f"tl.fromTo('#{ident} .strand',{{clipPath:'inset(0% 0% 100% 0%)'}},{{clipPath:'inset(0% 0% 0% 0%)',duration:0.9,stagger:0.14,ease:'power2.inOut'}},{t(at + 0.2)});")
    tweens.append(f"tl.fromTo('#{ident} .bindu',{{y:-30,opacity:0}},{{y:0,opacity:1,duration:0.55,ease:'bounce.out'}},{t(at + 1.15)});")
    sound(at + 1.15, "interface/drop_001.ogg", 0.6)
    return re.sub(r"<!--.*?-->", "", svg, flags=re.S)


def compose() -> None:
    # 1. Hook: the question, then the number it gets.
    hook = record["marathi"]["question"]
    card_scene("hook", 0.0, 5.0,
               f'<div id="hook-q" class="big" lang="mr">{html.escape(hook)}</div>'
               f'<div id="hook-shot" class="peek"><img src="assets/shots/marathi.png" alt=""></div>', "fade")
    used.add("marathi")
    rise("hook-shot", 1.5, 260)
    sound(0.25, "impact/impactSoft_medium_000.ogg", 0.6)
    sound(1.5, "interface/drop_001.ogg", 0.5)

    # 2. Name.
    card_scene("name", 5.0, 11.0,
               f'<div class="lockup">{mark("name-m", 5.2, 230)}<div id="name-t" class="title">Sindhu</div></div>'
               '<div id="name-s" class="sub">Ask about Maharashtra\'s groundwater and the Arabian Sea, in your own words.</div>'
               '<div id="name-l" class="row"><span class="chip">English</span><span class="chip" lang="hi">हिंदी</span>'
               '<span class="chip" lang="mr">मराठी</span></div>', "iris")
    rise("name-t", 5.4, 70)
    rise("name-s", 6.0)
    rise("name-l", 6.8)
    sound(5.4, "impact/impactBell_heavy_000.ogg", 0.4)
    tweens.append("tl.fromTo('#name-t',{scale:1},{scale:1.08,duration:3.4,ease:'none',immediateRender:false},7.5);")

    ask_scene("jalgaon", 11.0, 25.0, "jalgaon", "Ask a question", "A plain question gets the talukas, the figures and a chart.",
              "left", [(5.4, ANSWER), (8.6, CHART), (12.0, None)])
    ask_scene("compare", 25.0, 31.5, "compare", "Compare", "Two districts, side by side.", "wipe",
              [(4.2, CHART)], typed=1.2)
    ask_scene("trend", 31.5, 37.5, "trend", "Change over years", "The same place across three assessments.", "up",
              [(4.0, CHART)], typed=1.2)
    ask_scene("hindi", 37.5, 43.5, "hindi", "Hindi", "Ask in Hindi, read the answer in Hindi.", "left",
              [(3.9, ANSWER)], typed=1.2)
    ask_scene("english", 43.5, 48.0, "translate", "Follow up", "Ask for it in English. Same figures.", "zoom",
              [(3.0, ANSWER)], typed=0.8)
    ask_scene("marathi", 48.0, 53.0, "marathi", "Marathi", "A single district, with where it stands.", "wipe",
              [(3.4, CARD)], typed=1.0)

    # 7. Voice: the real recording, the words the app heard, then its answer.
    mic = record["voice"]["mic"]
    ring = (f'<div id="voice-ring" class="ring" style="left:{(mic["x"] + mic["width"] / 2) * CSS - 60:.0f}px;'
            f'top:{(mic["y"] + mic["height"] / 2) * CSS - 60:.0f}px"></div>')
    inner = (img("voice_idle") + f'<div id="voice-r" class="layer">{img("voice_recording")}</div>'
             + f'<div id="voice-h" class="layer">{img("voice_heard")}</div>'
             + f'<div id="voice-a" class="layer">{img("voice_answer")}</div>' + ring)
    scene("voice", 53.0, 62.5, head("voice", "Voice", "Speak in Hindi. Check the words, then send.", 53.0)
          + window("voice", inner), "left")
    camera("voice", 53.6, (0, 620, 1300))
    reveal("voice-r", 53.9, "interface/click_001.ogg")
    tweens.append("tl.fromTo('#voice-ring',{scale:0.6,opacity:0.9},{scale:1.7,opacity:0,duration:0.9,repeat:5,ease:'power1.out',immediateRender:false},54.0);")
    tweens.append("tl.set('#voice-ring',{opacity:0},0);")
    reveal("voice-h", 59.4)
    camera("voice", 60.3, None, 0.8)
    reveal("voice-a", 61.0)

    ask_scene("explain", 62.5, 68.5, "explain", "Plain words", "Official terms, explained simply.", "up",
              [(3.6, ANSWER)], typed=0.9)
    ask_scene("water", 68.5, 77.0, "water", "Water levels", "District readings from sensors, with the date of the last one.",
              "left", [(3.9, ANSWER), (6.0, CHART)], typed=1.0)
    ask_scene("profile", 77.0, 83.0, "profile", "Arabian Sea", "Temperature with depth, measured by Argo floats.",
              "iris", [(3.8, CHART)], typed=1.1)
    ask_scene("series", 83.0, 89.0, "series", "Arabian Sea", "Month by month through 2026.", "wipe",
              [(3.8, CHART)], typed=1.1)

    # 12. Trust: scroll the real result down to its source and the query that ran.
    scroll = f'<div id="trust-s" class="scroll">{img("trust")}</div>'
    scene("trust", 89.0, 99.0, head("trust", "Check it yourself", "Every answer shows its source, its period and the query.", 89.0)
          + window("trust", scroll), "up")
    tweens.append(f"tl.to('#trust-s',{{y:{-640 * K:.0f},duration:2,ease:'power2.inOut'}},90.6);")
    camera("trust", 92.8, (960, 120, 1440))
    tweens.append(f"tl.to('#trust-s',{{y:{-1560 * K:.0f},duration:2.6,ease:'power2.inOut'}},95.0);")
    sound(90.6, "casino/card-slide-1.ogg", 0.5)
    sound(95.0, "casino/card-slide-2.ogg", 0.5)

    ask_scene("refuse", 99.0, 104.0, "refuse", "When it does not know", "Not in the data? It says so.", "zoom",
              [(3.3, ANSWER)], typed=0.9)

    ask_scene("estimate", 104.0, 111.5, "estimate", "Estimates", "Two tested estimates, each with how far past ones missed.",
              "left", [(3.6, (0, 250, 1340))], typed=1.1)

    # The download: press the button under a chart, then show what is in the file.
    b = record["download"]["button"]
    bx, by = (b["x"] + b["width"] * 0.6) * CSS, (b["y"] + b["height"] / 2) * CSS
    rows = (SHOTS / "download.csv").read_text(encoding="utf-8-sig").splitlines()[:7]
    lines = "".join(f"<div>{html.escape(row) or '&nbsp;'}</div>" for row in rows)
    pointer = ('<svg id="download-p" class="pointer" viewBox="0 0 24 24"><path d="M4 2l15 12-7 1 4 7-3 1-4-7-5 4z" '
               'fill="#fff" stroke="#10262e" stroke-width="1.5"/></svg>')
    scene("download", 111.5, 118.0, head("download", "Take the data", "Download the figures behind a chart, with their source.", 111.5)
          + window("download", img("download_tall", style="position:absolute;left:0;top:0;width:1536px") + pointer)
          + f'<div id="download-f" class="file">{lines}</div>', "up")
    camera("download", 112.6, (960, 400, 1440))
    tweens.append(f"tl.fromTo('#download-p',{{opacity:0,x:{bx + 320:.0f},y:{by - 200:.0f}}},{{opacity:1,x:{bx:.0f},y:{by:.0f},duration:0.8,ease:'power2.inOut'}},113.4);")
    tweens.append("tl.to('#download-p',{scale:0.8,duration:0.1,yoyo:true,repeat:1},114.25);")
    sound(114.25, "ui/mouseclick1.ogg", 0.7)
    reveal("download-f", 114.8)

    # 14. How it works.
    steps = [("1", "Plan", "A model picks from fixed choices. It writes no numbers."),
             ("2", "Validate", "Code finds the places and dates and checks the plan."),
             ("3", "Query", "Fixed SQL runs on the loaded data."),
             ("4", "Answer", "Code fills every number and adds the source.")]
    cards = "".join(f'<div id="how-{n}" class="step"><div class="n">{n}</div><div class="st">{a}</div><div class="sd">{b}</div></div>'
                    for n, a, b in steps)
    card_scene("how", 118.0, 126.3, f'<div id="how-t" class="heading">The model never produces a number</div><div class="steps">{cards}</div>', "left")
    rise("how-t", 118.4)
    for i, (n, _, _) in enumerate(steps):
        rise(f"how-{n}", 119.2 + i * 1.09, 60)
        sound(119.2 + i * 1.09, "casino/card-place-1.ogg", 0.5)

    # 15. Keeping the data current.
    facts = [("Weekly", "While the app runs, it fetches new sensor and ocean readings."),
             ("Checked", "A download that is short or fails is turned away."),
             ("Kept", "The old data stays until the new data passes."),
             ("Yearly", "Assessments are not automated.")]
    cards = "".join(f'<div id="fresh-{i}" class="step"><div class="st">{a}</div><div class="sd">{b}</div></div>'
                    for i, (a, b) in enumerate(facts))
    card_scene("fresh", 126.3, 133.3, f'<div id="fresh-t" class="heading">The data keeps up</div><div class="steps">{cards}</div>', "up")
    rise("fresh-t", 126.6)
    for i in range(len(facts)):
        rise(f"fresh-{i}", 127.2 + i * 0.8, 60)
        sound(127.2 + i * 0.8, "casino/card-place-1.ogg", 0.5)

    # 16. Limits and close.
    card_scene("end", 133.3, TOTAL,
               f'<div class="lockup">{mark("end-m2", 133.4, 230)}<div id="end-t" class="title">Sindhu</div></div>'
               '<div id="end-s" class="sub">Maharashtra first. Yearly assessments, two tested estimates.</div>'
               '<div id="end-v" class="heading">Team VAST · Webathon 3.0</div>'
               '<div id="end-m" class="credit">Music: Sascha Ende, ende.app (CC BY 4.0)</div>', "iris")
    rise("end-t", 133.6, 60)
    rise("end-s", 134.1)
    rise("end-v", 134.8)
    rise("end-m", 135.4, 10)
    sound(133.6, "impact/impactBell_heavy_000.ogg", 0.45)


def audio() -> str:
    """Music (quieter while the recording speaks), the recording, and the effects."""
    tags = []
    for ident, start, length, volume, fade_in, fade_out in (
            ("m1", 0.0, 53.8, 0.30, 0.8, 0.4), ("m2", 53.8, 5.8, 0.07, 0.3, 0.3),
            ("m3", 59.6, TOTAL - 59.6, 0.30, 0.6, 3.0)):
        # The track is 117.3 s long, so the last part starts early enough to end with it.
        media = start - (TOTAL - 117.3) if ident == "m3" else start
        tags.append(f'<audio id="{ident}" data-start="{t(start)}" data-duration="{t(length)}" data-media-start="{t(media)}" '
                    f'data-track-index="10" data-volume="{volume}" data-fade-in="{fade_in}" data-fade-out="{fade_out}" '
                    f'src="assets/music/{MUSIC}"></audio>')
    tags.append('<audio id="vo" data-start="54.00" data-duration="5.26" data-track-index="11" data-volume="1" src="assets/voice.wav"></audio>')
    free: list[float] = []  # when each effects lane is next empty
    for n, (at, file, volume) in enumerate(sorted(sounds)):
        length = 0.13 if file.startswith("keyboard") else 0.8
        lane = next((i for i, until in enumerate(free) if until <= at), len(free))
        if lane == len(free):
            free.append(0.0)
        free[lane] = at + length
        tags.append(f'<audio id="s{n}" data-start="{t(at)}" data-duration="{length}" data-track-index="{12 + lane}" '
                    f'data-volume="{volume}" src="assets/sfx/{file}"></audio>')
    return "\n".join(tags)


FONTS_USED = [  # (fontsource package, file)
    ("anek-latin", "anek-latin-latin-600-normal.woff2"),
    ("anek-devanagari", "anek-devanagari-devanagari-600-normal.woff2"),
    ("noto-sans", "noto-sans-latin-400-normal.woff2"),
    ("noto-sans-devanagari", "noto-sans-devanagari-devanagari-400-normal.woff2"),
]

STYLE = """
@font-face{font-family:'SindhuHead';font-weight:600;src:url('assets/fonts/anek-latin-latin-600-normal.woff2')}
@font-face{font-family:'SindhuHeadDeva';font-weight:600;src:url('assets/fonts/anek-devanagari-devanagari-600-normal.woff2')}
@font-face{font-family:'SindhuBody';font-weight:400;src:url('assets/fonts/noto-sans-latin-400-normal.woff2')}
@font-face{font-family:'SindhuBodyDeva';font-weight:400;src:url('assets/fonts/noto-sans-devanagari-devanagari-400-normal.woff2')}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1920px;height:1080px;overflow:hidden;background:#10262e}
#root{position:relative;width:1920px;height:1080px;overflow:hidden;background:#10262e;
  font-family:'SindhuBody','SindhuBodyDeva',sans-serif;color:#f5f8f8}
.scene{position:absolute;inset:0;overflow:hidden}
.stage{position:absolute;inset:0;background:radial-gradient(1400px 900px at 82% -10%,#0b5563 0%,#10262e 62%)}
.head{position:absolute;left:192px;top:42px;width:1536px}
.kicker{font-size:28px;color:#bfe3e0;letter-spacing:4px;text-transform:uppercase}
.caption{font-family:'SindhuHead','SindhuHeadDeva',sans-serif;font-size:58px;line-height:1.3}
.window{position:absolute;left:192px;top:184px;width:1536px;height:864px;overflow:hidden;border-radius:18px;
  background:#f5f8f8;box-shadow:0 40px 90px rgba(0,0,0,.45)}
.cam{position:absolute;left:0;top:0;width:1536px;height:864px;transform-origin:0 0}
.cam img{position:absolute;left:0;top:0;width:1536px;height:auto}
.layer{position:absolute;left:0;top:0;width:1536px;height:864px;opacity:0}
.scroll{position:absolute;left:0;top:0;width:1536px}
.cover{position:absolute;background:#fcfefe}
.pointer{position:absolute;left:0;top:0;width:52px;height:52px;opacity:0;transform-origin:0 0}
.file{position:absolute;left:250px;top:680px;width:1420px;background:#10262e;color:#f5f8f8;border:2px solid #bfe3e0;
  border-radius:16px;padding:24px 36px;font:26px/1.45 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;overflow:hidden;opacity:0;box-shadow:0 30px 70px rgba(0,0,0,.45)}
.ring{position:absolute;width:120px;height:120px;border-radius:60px;border:6px solid #b3261e}
.card{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:34px;padding:96px;text-align:center}
.title{font-family:'SindhuHead',sans-serif;font-size:220px;line-height:1.1}
.sub{font-size:44px;line-height:1.5;max-width:1300px;color:#bfe3e0}
.heading{font-family:'SindhuHead',sans-serif;font-size:64px;line-height:1.3}
.lockup{display:flex;align-items:center;gap:56px}
.lockup svg{flex:none;border-radius:50%;box-shadow:0 0 0 3px rgba(191,227,224,.35)}
.credit{font-size:28px;color:#8fb0b6}
.big{font-family:'SindhuHead','SindhuHeadDeva',sans-serif;font-size:66px;line-height:1.5;max-width:1600px}
.row{display:flex;gap:24px}
.chip{font-size:36px;line-height:1.6;padding:8px 36px;border:2px solid #bfe3e0;border-radius:40px}
.peek{width:1040px;height:585px;border-radius:18px;overflow:hidden;box-shadow:0 40px 90px rgba(0,0,0,.5)}
.peek img{width:1040px}
.steps{display:flex;gap:28px}
.step{width:400px;min-height:430px;background:#f5f8f8;color:#10262e;border-radius:18px;padding:40px 32px;text-align:left}
.n{font-family:'SindhuHead',sans-serif;font-size:80px;color:#0b5563}
.st{font-family:'SindhuHead',sans-serif;font-size:52px;margin:8px 0 20px}
.sd{font-size:32px;line-height:1.5;color:#2f4a53}
"""


def copy_assets(voice: Path) -> None:
    for folder in ("shots", "fonts", "music", "sfx"):
        (OUT / "assets" / folder).mkdir(parents=True, exist_ok=True)
    for name in used:
        shutil.copy(SHOTS / f"{name}.png", OUT / "assets" / "shots")
    for file in {file for _, file, _ in sounds}:
        target = OUT / "assets" / "sfx" / file
        target.parent.mkdir(exist_ok=True)
        shutil.copy(BRAG / "sfx" / file, target)
    shutil.copy(BRAG / "music" / MUSIC, OUT / "assets" / "music")
    shutil.copy(voice, OUT / "assets" / "voice.wav")
    for home, font in FONTS_USED:
        shutil.copy(FONTS / home / "files" / font, OUT / "assets" / "fonts")


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--voice", type=Path, required=True)
    args = args.parse_args()
    compose()
    copy_assets(args.voice)
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=1920, height=1080">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>{STYLE}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
{chr(10).join(scenes)}
{audio()}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(tweens)}
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;
</script>
</body>
</html>
"""
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote {OUT / 'index.html'}: {len(scenes)} scenes, {len(tweens)} tweens, {len(sounds)} effects")


if __name__ == "__main__":
    main()

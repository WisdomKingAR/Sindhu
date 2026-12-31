"""Screenshot every feature of the running app for the demo video.

Asks real questions (uses the planner's free quota). Start the api and web servers first, then:
  deck/.venv/Scripts/python deck/capture_video.py --voice path/to/hindi.wav [names...]
Screens go to brag-output/assets/, with the answers and element positions in shots.json.
Name one or more shots to take only those again.
"""
import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "brag-output" / "assets"
WIDE = {"width": 1200, "height": 675}
TALL = {"width": 1200, "height": 1500}
GAP_MS = 7000  # between questions, to stay inside the free rate limit

# Each list is one conversation, so follow-ups such as "translate" have something to follow.
CONVERSATIONS = [
    [("jalgaon", "Which talukas in Jalgaon district are over-exploited?")],
    [("compare", "Compare stage of extraction in Nashik and Pune"),
     ("trend", "How has stage of groundwater extraction changed in Latur?")],
    [("hindi", "जलगाँव जिले में कौन से तालुका अति-दोहित हैं?"),
     ("translate", "translate it to english")],
    [("marathi", "लातूर जिल्ह्यातील भूजल उपसा टक्केवारी किती आहे?")],
    [("explain", "What is semi-critical?")],
    [("water", "What is the water level in Amravati?")],
    [("profile", "Show a temperature and depth profile in the Arabian Sea")],
    [("series", "How has sea surface temperature changed in the Arabian Sea?")],
    [("refuse", "What is the nitrate level in Nagpur's water?")],
    [("estimate", "Estimate the water level in Pune for October 2027")],
    [("download", "Which talukas in Jalgaon district are over-exploited?")],
]


def box(page, selector):
    found = page.locator(selector).first
    return found.bounding_box() if found.count() else None


def ask(page, name, question, record):
    page.fill("#question", question)
    page.screenshot(path=OUT / f"{name}_ask.png")
    composer = box(page, "#question")
    with page.expect_response(lambda r: r.url.endswith("/api/chat"), timeout=90000) as info:
        page.keyboard.press("Enter")
    reply = info.value.json()
    page.wait_for_timeout(3000)  # let the chart draw
    page.screenshot(path=OUT / f"{name}.png")
    record[name] = {
        "question": question,
        "status": info.value.status,
        "reply": reply,
        "composer": composer,
        "panel": box(page, "main > section:nth-of-type(2)"),
    }
    page.set_viewport_size(TALL)
    page.wait_for_timeout(1200)
    page.screenshot(path=OUT / f"{name}_tall.png")
    page.set_viewport_size(WIDE)
    print(name, info.value.status, reply.get("type"), reply.get("text", "")[:110], flush=True)


def trust(page, record):
    """Open the sources and the query under the current answer."""
    page.set_viewport_size(TALL)
    page.locator("summary").last.click()
    page.wait_for_timeout(800)
    page.screenshot(path=OUT / "trust.png")
    record["trust"] = {"panel": box(page, "main > section:nth-of-type(2)"),
                       "query": box(page, "details")}
    page.set_viewport_size(WIDE)


def download(page, record):
    """Find the CSV button under the chart, press it and keep the file it gives."""
    page.set_viewport_size(TALL)
    button = page.get_by_role("button", name="Download CSV")
    button.wait_for()
    page.wait_for_timeout(1200)
    page.screenshot(path=OUT / "download_tall.png")
    record["download"]["button"] = button.bounding_box()
    with page.expect_download() as info:
        button.click()
    info.value.save_as(OUT / "download.csv")
    page.set_viewport_size(WIDE)


def voice(browser_type, wav, record):
    browser = browser_type.launch(channel="msedge", args=[
        "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
        f"--use-file-for-fake-audio-capture={wav}"])
    context = browser.new_context(viewport=WIDE, device_scale_factor=2, color_scheme="light",
                                  permissions=["microphone"])
    page = context.new_page()
    page.goto("http://localhost:5173", wait_until="networkidle")
    page.locator("header select").select_option("hi")
    mic = page.locator("form button[type=button]")
    mic.wait_for()
    page.screenshot(path=OUT / "voice_idle.png")
    record["voice"] = {"mic": mic.bounding_box(), "composer": box(page, "#question")}
    with page.expect_response(lambda r: "/api/voice/transcribe" in r.url, timeout=300000) as info:
        mic.click()
        page.wait_for_timeout(1500)
        page.screenshot(path=OUT / "voice_recording.png")
        page.wait_for_timeout(3900)  # the clip is 5.3 s
        mic.click()
    page.wait_for_timeout(800)
    page.screenshot(path=OUT / "voice_heard.png")
    record["voice"]["heard"] = info.value.json()
    print("voice", info.value.status, info.value.json(), flush=True)
    ask(page, "voice_answer", page.input_value("#question"), record)
    browser.close()


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--voice", type=Path)
    args.add_argument("names", nargs="*")
    args = args.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    book = OUT / "shots.json"
    record = json.loads(book.read_text(encoding="utf-8")) if book.exists() else {}

    def wanted(name):
        return not args.names or name in args.names

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        for conversation in CONVERSATIONS:
            if not any(wanted(name) for name, _ in conversation):
                continue
            page = browser.new_page(viewport=WIDE, device_scale_factor=2, color_scheme="light")
            page.goto("http://localhost:5173", wait_until="networkidle")
            if not record.get("home"):
                page.screenshot(path=OUT / "home.png")
                record["home"] = {"composer": box(page, "#question")}
            for name, question in conversation:
                ask(page, name, question, record)
                if name == "jalgaon":
                    trust(page, record)
                if name == "download":
                    download(page, record)
                page.wait_for_timeout(GAP_MS)
            page.close()
        browser.close()
        if args.voice and wanted("voice"):
            voice(p.chromium, args.voice.resolve(), record)
    book.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

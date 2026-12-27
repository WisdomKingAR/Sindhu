"""Screenshot the running app into deck/shots/. Asks ONE real question (uses quota).

Start the api and web servers first (.claude/launch.json), then:
  deck/.venv/Scripts/python deck/capture.py
Uses the installed Edge, so no browser is downloaded.
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

SHOTS = Path(__file__).resolve().parent / "shots"
QUESTION = "Which talukas in Jalgaon district are over-exploited?"

SHOTS.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width": 1180, "height": 760},
                            device_scale_factor=2, color_scheme="light")
    page.goto("http://localhost:5173", wait_until="networkidle")
    page.fill("#question", QUESTION)
    page.keyboard.press("Enter")
    page.wait_for_selector("text=/Raver|not reachable|Wait a minute/i", timeout=40000)
    page.wait_for_timeout(2500)  # let the chart draw
    page.screenshot(path=SHOTS / "answer.png")
    browser.close()
print("wrote", SHOTS / "answer.png")

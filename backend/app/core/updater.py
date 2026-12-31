"""Runs the weekly data update while the app is up, when AUTO_UPDATE is on.

The update is a separate process, so the server never opens the database to write.
"""

import logging
import subprocess
import sys
import threading
from pathlib import Path

FIRST_CHECK_S = 180
EVERY_S = 3600
LIMIT_S = 2 * 3600  # a run stuck longer than this is stopped
BACKEND = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)


def in_tests() -> bool:
    return "pytest" in sys.modules


def _loop(stop: threading.Event) -> None:
    wait = FIRST_CHECK_S
    while not stop.wait(wait):
        wait = EVERY_S
        try:
            subprocess.run(
                [sys.executable, "-m", "ingest.update", "--if-due"],
                cwd=BACKEND,
                check=False,
                timeout=LIMIT_S,
            )
        except Exception:  # the app carries on, and tries again later
            logger.exception("The data update did not run")


def start(enabled: bool) -> threading.Event | None:
    """Start the timer. Setting the returned event stops it."""
    if not enabled or in_tests():
        return None
    stop = threading.Event()
    threading.Thread(target=_loop, args=(stop,), daemon=True, name="updater").start()
    return stop

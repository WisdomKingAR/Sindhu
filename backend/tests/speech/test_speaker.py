"""One job at a time, with a fake worker, and the framing with a tiny real one."""

import sys
from pathlib import Path

import pytest

from app.features.speech.service import (
    MAX_SPOKEN_CHARS,
    Busy,
    Speaker,
    TooLong,
    Unavailable,
    Worker,
)

FOLDERS = (Path("model"), None)


class FakeWorker:
    def __init__(self) -> None:
        self.said: list[str] = []
        self.closed = False
        self.during = lambda: None
        self.error: Exception | None = None

    def say(self, text: str, description: str) -> bytes:
        self.said.append(text)
        self.during()
        if self.error:
            raise self.error
        return b"RIFF"

    def close(self) -> None:
        self.closed = True


def speaker(workers: list[FakeWorker], **changes: object) -> Speaker:
    def start(model: Path, voice: Path | None) -> FakeWorker:
        workers.append(FakeWorker())
        return workers[-1]

    settings = {
        "enabled": True,
        "find": lambda: FOLDERS,
        "start": start,
        "installed": lambda: True,
    }
    return Speaker(**(settings | changes))


def test_ready_only_when_set_up_and_loads_nothing() -> None:
    workers: list[FakeWorker] = []
    assert speaker(workers).ready()
    assert not speaker(workers, enabled=False).ready()
    assert not speaker(workers, installed=lambda: False).ready()
    assert not speaker(workers, find=lambda: None).ready()
    assert workers == []
    with pytest.raises(Unavailable):
        speaker(workers, find=lambda: None).say("Safe.", "en")


def test_the_model_gets_words_not_digits_and_stays_loaded() -> None:
    workers, freed = [], []
    used = speaker(workers, before_load=lambda: freed.append(True))
    used.say("Stage 45.12%.", "en")
    used.say("Safe.", "en")
    used.release()
    assert workers[0].said[0] == "Stage forty five point one two percent."
    assert len(workers) == 1 and len(freed) == 1 and workers[0].closed


def test_long_text_is_refused_before_the_model_is_loaded() -> None:
    workers: list[FakeWorker] = []
    with pytest.raises(TooLong):
        speaker(workers).say("word " * MAX_SPOKEN_CHARS, "en")
    assert workers == []


def test_a_second_job_is_turned_away_and_release_waits() -> None:
    workers: list[FakeWorker] = []
    used = speaker(workers)
    used.say("Safe.", "en")

    def meanwhile() -> None:
        with pytest.raises(Busy):
            used.say("Safe.", "en")
        used.release()  # must not end a worker in the middle of a job

    workers[0].during = meanwhile
    assert used.say("Safe.", "en") == b"RIFF"
    assert not workers[0].closed
    used.release()


def test_a_failed_worker_is_replaced_next_time() -> None:
    workers: list[FakeWorker] = []
    used = speaker(workers)
    used.say("Safe.", "en")
    workers[0].error = Unavailable()
    with pytest.raises(Unavailable):
        used.say("Safe.", "en")
    used.say("Safe.", "en")
    assert workers[0].closed and len(workers) == 2
    used.release()


# Speaks the same framing as speech/worker.py, without a model.
ECHO = """
import json, os, struct, sys, time
def send(data):
    sys.stdout.buffer.write(struct.pack(">I", len(data)) + data)
    sys.stdout.buffer.flush()
secrets = sorted(k for k in os.environ if "API_KEY" in k or "TOKEN" in k)
send(json.dumps({"ok": True}).encode())
for line in sys.stdin.buffer:
    text = json.loads(line)["text"]
    if text == "hang":
        time.sleep(60)
    if text == "bad":
        send(json.dumps({"ok": False, "error": "ValueError"}).encode())
        continue
    send(json.dumps({"ok": True}).encode())
    send(f"{text}|{secrets}|{os.environ['HF_HUB_OFFLINE']}".encode())
"""


def test_the_worker_gets_no_secrets_and_stays_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    monkeypatch.setenv("HF_TOKEN", "not-a-real-token")
    script = tmp_path / "echo.py"
    script.write_text(ECHO, encoding="utf-8")
    worker = Worker([sys.executable, str(script)], load_seconds=30)
    try:
        assert worker.say("नमस्कार", "voice") == "नमस्कार|[]|1".encode()
        with pytest.raises(Unavailable):
            worker.say("bad", "voice")
        with pytest.raises(Unavailable):
            worker.say("hang", "voice", seconds=1)
    finally:
        worker.close()

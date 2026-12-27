"""One speech job at a time, in a worker process started on first use."""

import importlib.util
import json
import logging
import os
import struct
import subprocess
import time
from collections.abc import Callable
from pathlib import Path
from threading import Lock, Timer
from typing import Protocol

from app.features.speech import pinned
from app.features.speech.text import spoken

BACKEND = Path(__file__).resolve().parents[3]
TTS_PYTHON = (
    BACKEND / ".venv-tts" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
)
WORKER = Path(__file__).with_name("worker.py")

# Longer text would not fit in the 30 seconds the model can make, and would take
# many minutes to make.
MAX_SPOKEN_CHARS = 300
LOAD_SECONDS = 300
JOB_SECONDS = 900  # a CPU is slow (docs/15)
IDLE_SECONDS = 600  # then the worker is ended to give the memory back

# Speakers the model card recommends. It names none for Konkani.
SPEAKERS = {
    "en": "Thoma",
    "hi": "Rohit",
    "mr": "Sanjay",
    "gu": "Yash",
    "kn": "Suresh",
    "ml": "Anjali",
}
STYLE = (
    "{who} voice is clear, at a moderate pace, recorded very close with almost no"
    " background noise."
)

logger = logging.getLogger(__name__)


class Unavailable(Exception):
    """Speech output cannot be used on this machine."""


class Busy(Exception):
    """Another sentence is being read."""


class TooLong(ValueError):
    """The text would take too long to read aloud."""


class Speaks(Protocol):
    def say(self, text: str, description: str) -> bytes: ...
    def close(self) -> None: ...


def description(language: str) -> str:
    who = f"{SPEAKERS[language]}'s" if language in SPEAKERS else "A female speaker's"
    return STYLE.format(who=who)


def find_folders() -> tuple[Path, Path | None] | None:
    """The model folder and, if present, the voice tokenizer. Never goes online."""
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        return None

    def local(repo: str, revision: str, files: tuple[str, ...]) -> Path | None:
        try:
            folder = snapshot_download(repo, revision=revision, local_files_only=True)
        except Exception:  # noqa: BLE001 - not downloaded
            return None
        folder = Path(folder)
        return folder if all((folder / name).is_file() for name in files) else None

    model = local(pinned.REPO, pinned.REVISION, pinned.FILES)
    if model is None:
        return None
    voice = local(pinned.VOICE_REPO, pinned.VOICE_REVISION, pinned.VOICE_FILES)
    return model, voice


def installed() -> bool:
    """The speech environment, and the library that writes numbers as words."""
    return TTS_PYTHON.is_file() and (
        importlib.util.find_spec("indic_numtowords") is not None
    )


def _clean_environment() -> dict[str, str]:
    """The worker gets no key or token, and is told not to go online."""
    secret = ("KEY", "TOKEN", "SECRET", "PASSWORD")
    env = {
        name: value
        for name, value in os.environ.items()
        if not any(word in name.upper() for word in secret)
    }
    return env | {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}


class Worker:
    """The other process and the framing of its replies."""

    def __init__(self, command: list[str], load_seconds: float = LOAD_SECONDS) -> None:
        self._process = subprocess.Popen(  # our own file, no shell
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=_clean_environment(),
        )
        try:
            self._check(load_seconds)
        except Unavailable:
            self.close()
            raise

    def _read(self) -> bytes:
        def exactly(count: int) -> bytes:
            data = self._process.stdout.read(count)
            if len(data) != count:
                raise Unavailable("The speech process stopped.")
            return data

        return exactly(struct.unpack(">I", exactly(4))[0])

    def _check(self, seconds: float) -> None:
        """Read a header. A process that takes too long is ended."""
        timer = Timer(seconds, self._process.kill)
        timer.start()
        try:
            header = json.loads(self._read())
        finally:
            timer.cancel()
        if not header["ok"]:
            logger.error("Speech output failed: %s", header.get("error"))
            raise Unavailable("The speech process could not do it.")

    def say(self, text: str, description: str, seconds: float = JOB_SECONDS) -> bytes:
        job = {"text": text, "description": description}
        try:
            self._process.stdin.write(json.dumps(job).encode() + b"\n")
            self._process.stdin.flush()
        except OSError:
            raise Unavailable("The speech process stopped.") from None
        self._check(seconds)
        timer = Timer(seconds, self._process.kill)
        timer.start()
        try:
            return self._read()
        finally:
            timer.cancel()

    def close(self) -> None:
        self._process.kill()
        self._process.wait(timeout=30)
        for pipe in (self._process.stdin, self._process.stdout):
            pipe.close()


def start_worker(model: Path, voice: Path | None) -> Speaks:
    command = [str(TTS_PYTHON), "-I", str(WORKER), str(model)]
    return Worker(command + ([str(voice)] if voice else []))


class Speaker:
    """At most one worker and one job."""

    def __init__(
        self,
        *,
        enabled: bool,
        find: Callable[[], tuple[Path, Path | None] | None] = find_folders,
        start: Callable[[Path, Path | None], Speaks] = start_worker,
        installed: Callable[[], bool] = installed,
        before_load: Callable[[], None] = lambda: None,
        idle_seconds: float = IDLE_SECONDS,
    ) -> None:
        self._enabled = enabled
        self._find = find
        self._start = start
        self._installed = installed
        self._before_load = before_load
        self._idle_seconds = idle_seconds
        self._worker: Speaks | None = None
        self._idle: Timer | None = None
        self._lock = Lock()

    def ready(self) -> bool:
        """Whether it is worth showing the button. Loads nothing."""
        return self._enabled and self._installed() and self._find() is not None

    def say(self, text: str, language: str) -> bytes:
        """WAV of the text. Raises Unspeakable, TooLong, Busy or Unavailable."""
        said = spoken(text, language)
        if len(said) > MAX_SPOKEN_CHARS:
            raise TooLong
        if not self._lock.acquire(blocking=False):
            raise Busy
        try:
            if self._idle:
                self._idle.cancel()
            began = time.monotonic()
            audio = self._run(said, language)
            logger.info(
                "speech language=%s seconds=%.0f bytes=%d",
                language,
                time.monotonic() - began,
                len(audio),
            )
            return audio
        finally:
            self._lock.release()

    def _run(self, said: str, language: str) -> bytes:
        if self._worker is None:
            folders = self._find() if self.ready() else None
            if folders is None:
                raise Unavailable("Speech output is not set up.")
            self._before_load()
            self._worker = self._start(*folders)
        try:
            audio = self._worker.say(said, description(language))
        except Unavailable:
            self._drop()  # start afresh next time
            raise
        self._idle = Timer(self._idle_seconds, self.release)
        self._idle.daemon = True
        self._idle.start()
        return audio

    def _drop(self) -> None:
        if self._worker is not None:
            self._worker.close()
            self._worker = None

    def release(self) -> None:
        """End the worker unless it is reading something."""
        if not self._lock.acquire(blocking=False):
            return
        try:
            self._drop()
        finally:
            self._lock.release()

"""The speech model: find it, check it, load it on first use, run it.

The model comes with its own Python code, which runs on this machine. So one commit
is pinned, its code was read before first use, its hash is checked before every
load, and nothing is downloaded while the app runs. The class is built from the
local folder because its from_pretrained() ignores the commit and goes online.
"""

import hashlib
import importlib.util
import logging
import sys
from collections.abc import Callable
from pathlib import Path
from threading import Lock

REPO = "ai4bharat/indic-conformer-600m-multilingual"
REVISION = "2a77d305038dfc502fd9464e7d028b90381976cb"
# SHA-256 of model_onnx.py at that commit. Read the new code before changing either.
CODE_SHA256 = "700f1897493f68fc522ce73dd7f91aa39b28fc20285d3d635e92de241b3910ae"
CODE_FILE = "model_onnx.py"

LANGUAGES = ("hi", "mr")
BETA_LANGUAGES = ("gu", "kn", "kok", "ml")  # not checked by a speaker

LIBRARIES = ("torch", "transformers", "onnxruntime", "numpy", "huggingface_hub")
# A few of the files. Enough to tell a finished download from a missing one.
NEEDED = (
    CODE_FILE,
    "assets/preprocessor.ts",
    "assets/encoder.onnx",
    "assets/ctc_decoder.onnx",
    "assets/vocab.json",
    "assets/language_masks.json",
)

Transcribe = Callable[[bytes, str], str]
logger = logging.getLogger(__name__)


class Unavailable(Exception):
    """Voice input cannot be used on this machine."""


def libraries_installed() -> bool:
    return all(importlib.util.find_spec(name) is not None for name in LIBRARIES)


def find_model() -> Path | None:
    """The downloaded folder of the pinned commit. Never goes online."""
    try:
        from huggingface_hub import snapshot_download

        folder = Path(snapshot_download(REPO, revision=REVISION, local_files_only=True))
    except Exception:  # noqa: BLE001 - not installed or not downloaded
        return None
    return folder if all((folder / name).is_file() for name in NEEDED) else None


def load_model(folder: Path, decoding: str = "ctc") -> Transcribe:
    """Run the reviewed model code from the local folder."""
    code = folder / CODE_FILE
    if hashlib.sha256(code.read_bytes()).hexdigest() != CODE_SHA256:
        raise Unavailable("The model code is not the reviewed version.")

    import torch

    spec = importlib.util.spec_from_file_location("indic_conformer_onnx", code)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    # FRAME_DURATION_MS is the model's own default. Passing it keeps it quiet.
    config = module.IndicASRConfig(ts_folder=str(folder), FRAME_DURATION_MS=0.08)
    model = module.IndicASRModel(config)

    def transcribe(pcm: bytes, language: str) -> str:
        samples = torch.frombuffer(bytearray(pcm), dtype=torch.int16)
        wav = samples.float().unsqueeze(0) / 32768
        with torch.inference_mode():
            return model(wav, language, decoding)

    return transcribe


class Recognizer:
    """One model in memory, one recording at a time."""

    def __init__(
        self,
        *,
        enabled: bool,
        find: Callable[[], Path | None] = find_model,
        load: Callable[[Path], Transcribe] = load_model,
        libraries: Callable[[], bool] = libraries_installed,
    ) -> None:
        self._enabled = enabled
        self._find = find
        self._load = load
        self._libraries = libraries
        self._transcribe: Transcribe | None = None
        self._broken = False
        self._lock = Lock()

    def ready(self) -> bool:
        """Whether it is worth showing a microphone. Loads nothing."""
        if not self._enabled or self._broken:
            return False
        if self._transcribe is not None:
            return True
        return self._libraries() and self._find() is not None

    def transcribe(self, pcm: bytes, language: str) -> str:
        if language not in LANGUAGES + BETA_LANGUAGES:
            raise ValueError("language not offered")
        with self._lock:
            if self._transcribe is None:
                self._transcribe = self._first_load()
            return self._transcribe(pcm, language).strip()

    def release(self) -> None:
        """Drop the model unless a recording is being written out."""
        if not self._lock.acquire(blocking=False):
            return
        try:
            self._transcribe = None
        finally:
            self._lock.release()

    def _first_load(self) -> Transcribe:
        folder = self._find() if self.ready() else None
        if folder is None:
            raise Unavailable
        try:
            return self._load(folder)
        except Exception as error:  # noqa: BLE001 - say so once and stop trying
            self._broken = True
            logger.error("The speech model did not load: %s", type(error).__name__)
            raise Unavailable from None

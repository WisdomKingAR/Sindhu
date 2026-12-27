"""Finding, checking and lazily loading the model, with a fake one."""

import hashlib
import sys
from pathlib import Path

import pytest

from app.features.voice import recognizer as voice
from app.features.voice.recognizer import Recognizer, Unavailable

PCM = bytes(32000)


class FakeLoad:
    def __init__(self, error: Exception | None = None) -> None:
        self.loaded: list[Path] = []
        self.heard: list[tuple[int, str]] = []
        self.error = error

    def __call__(self, folder: Path):
        self.loaded.append(folder)
        if self.error:
            raise self.error

        def transcribe(pcm: bytes, language: str) -> str:
            self.heard.append((len(pcm), language))
            return "  नमस्ते  "

        return transcribe


def make(load: FakeLoad, folder: Path | None = Path("model"), libraries: bool = True):
    return Recognizer(
        find=lambda: folder, load=load, libraries=lambda: libraries, enabled=True
    )


def test_the_model_is_loaded_on_first_use_and_only_once() -> None:
    load = FakeLoad()
    recognizer = make(load)
    assert recognizer.ready() and load.loaded == []
    assert recognizer.transcribe(PCM, "hi") == "नमस्ते"
    recognizer.transcribe(PCM, "mr")
    assert len(load.loaded) == 1
    assert load.heard == [(32000, "hi"), (32000, "mr")]


@pytest.mark.parametrize(
    "parts",
    [{"libraries": False}, {"folder": None}],
)
def test_not_ready_without_libraries_or_model(parts: dict) -> None:
    load = FakeLoad()
    recognizer = make(load, **parts)
    assert not recognizer.ready()
    with pytest.raises(Unavailable):
        recognizer.transcribe(PCM, "hi")
    assert load.loaded == []


def test_switched_off_is_not_ready() -> None:
    recognizer = Recognizer(
        find=lambda: Path("model"),
        load=FakeLoad(),
        libraries=lambda: True,
        enabled=False,
    )
    assert not recognizer.ready()


def test_a_model_that_will_not_load_is_not_tried_again() -> None:
    load = FakeLoad(error=MemoryError())
    recognizer = make(load)
    for _ in range(2):
        with pytest.raises(Unavailable):
            recognizer.transcribe(PCM, "hi")
    assert len(load.loaded) == 1
    assert not recognizer.ready()


def test_a_language_the_model_is_not_offered_for_is_refused() -> None:
    with pytest.raises(ValueError):
        make(FakeLoad()).transcribe(PCM, "en")


def test_the_revision_is_pinned_to_a_full_commit() -> None:
    assert len(voice.REVISION) == 40 and len(voice.CODE_SHA256) == 64


def test_code_that_was_not_reviewed_is_never_run(tmp_path: Path) -> None:
    marker = tmp_path / "ran"
    (tmp_path / "model_onnx.py").write_text(
        f"open({str(marker)!r}, 'w').close()", encoding="utf-8"
    )
    with pytest.raises(Unavailable):
        voice.load_model(tmp_path)
    assert not marker.exists()


def test_the_loader_calls_the_model_class_and_not_its_downloader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pytest.importorskip("torch")
    code = (
        "class IndicASRConfig:\n"
        "    def __init__(self, **settings):\n"
        "        self.__dict__.update(settings)\n"
        "class IndicASRModel:\n"
        "    def __init__(self, config):\n"
        "        self.config = config\n"
        "    @classmethod\n"
        "    def from_pretrained(cls, *args, **kwargs):\n"
        "        raise AssertionError('this would reach the network')\n"
        "    def __call__(self, wav, language, decoding):\n"
        "        return f'{tuple(wav.shape)} {wav.min().item()} "
        "{language} {decoding}'\n"
    )
    path = tmp_path / "model_onnx.py"
    path.write_bytes(code.encode())
    monkeypatch.setattr(voice, "CODE_SHA256", hashlib.sha256(code.encode()).hexdigest())
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    transcribe = voice.load_model(tmp_path)
    # -32768 as a little-endian sample becomes -1.0
    assert transcribe(b"\x00\x80" * 8000, "hi") == "(1, 8000) -1.0 hi ctc"


def test_looking_for_a_model_that_is_not_there(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    hub = pytest.importorskip("huggingface_hub")

    def missing(*_args, **kwargs):
        assert kwargs["local_files_only"] is True
        assert kwargs["revision"] == voice.REVISION
        raise OSError("not in the cache")

    monkeypatch.setattr(hub, "snapshot_download", missing)
    assert voice.find_model() is None
    # A folder left by a broken download does not count.
    monkeypatch.setattr(hub, "snapshot_download", lambda *_a, **_k: str(tmp_path))
    assert voice.find_model() is None

"""The two read aloud routes, with a fake worker."""

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.features.speech import route
from app.features.speech.service import Speaker, Unavailable
from app.main import app

PATH = "/api/speech"
TEXT = "Nashik: 45.12%."


class FakeWorker:
    error: Exception | None = None

    def say(self, text: str, description: str) -> bytes:
        if self.error:
            raise self.error
        return b"RIFFaudio"

    def close(self) -> None:
        pass


@pytest.fixture
def worker() -> FakeWorker:
    return FakeWorker()


def serve(worker: FakeWorker, installed: bool = True) -> TestClient:
    speaker = Speaker(
        enabled=True,
        find=lambda: (Path("model"), None),
        start=lambda *_: worker,
        installed=lambda: installed,
        idle_seconds=60,
    )
    app.dependency_overrides[route.get_speaker] = lambda: speaker
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def client(worker: FakeWorker) -> Iterator[TestClient]:
    route.PER_MINUTE.clear()
    yield serve(worker)
    app.dependency_overrides.clear()


def speak(client: TestClient, text: str = TEXT, language: str = "en"):
    return client.post(PATH, json={"text": text, "language": language})


def test_off_until_someone_turns_it_on() -> None:
    """Some figures were spoken wrongly when this was checked (docs/15)."""
    assert Settings.model_fields["speech_output"].default is False


def test_capabilities(client: TestClient, worker: FakeWorker) -> None:
    assert "hi" in client.get(PATH).json()["languages"]
    assert serve(worker, installed=False).get(PATH).json()["languages"] == []


def test_audio_is_not_cached_or_logged(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO):
        response = speak(client)
    assert response.status_code == 200 and response.content == b"RIFFaudio"
    assert response.headers["content-type"] == "audio/wav"
    assert response.headers["cache-control"] == "no-store"
    assert "Nashik" not in caplog.text and "45" not in caplog.text


@pytest.mark.parametrize(
    "body",
    [
        {"text": TEXT, "language": "fr"},
        {"text": "", "language": "en"},
        {"text": "a" * (route.MAX_CHARS + 1), "language": "en"},
        {"text": "word " * 100, "language": "en"},  # too long once spoken
        {"text": TEXT},
    ],
)
def test_what_is_refused(client: TestClient, body: dict) -> None:
    response = client.post(PATH, json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_a_failing_worker_is_503(client: TestClient, worker: FakeWorker) -> None:
    worker.error = Unavailable()
    response = speak(client)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SPEECH_UNAVAILABLE"


def test_rate_limit(client: TestClient) -> None:
    for _ in range(route.PER_MINUTE.limit):
        speak(client)
    assert speak(client).status_code == 429

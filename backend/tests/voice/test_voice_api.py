"""The two voice routes, with a fake model."""

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_voice_audio import wav

from app.features.voice import route
from app.features.voice.audio import MAX_AUDIO_BYTES
from app.features.voice.recognizer import Recognizer
from app.main import app

SPOKEN = "नाशिक जिल्ह्यात भूजल किती आहे"
PATH = "/api/voice/transcribe"
AUDIO = {"Content-Type": "audio/wav"}


class FakeModel:
    def __init__(self) -> None:
        self.reply: str | Exception = SPOKEN
        self.calls: list[str] = []

    def __call__(self, _folder: Path):
        def transcribe(_pcm: bytes, language: str) -> str:
            self.calls.append(language)
            if isinstance(self.reply, Exception):
                raise self.reply
            return self.reply

        return transcribe


@pytest.fixture
def model() -> FakeModel:
    return FakeModel()


def serve(model: FakeModel, installed: bool = True) -> TestClient:
    recognizer = Recognizer(
        find=lambda: Path("model"),
        load=model,
        libraries=lambda: installed,
        enabled=True,
    )
    app.dependency_overrides[route.get_recognizer] = lambda: recognizer
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def client(model: FakeModel) -> Iterator[TestClient]:
    route.PER_MINUTE.clear()
    yield serve(model)
    app.dependency_overrides.clear()


def send(client: TestClient, language: str = "mr", data: bytes | None = None, **extra):
    return client.post(
        PATH,
        params={"language": language},
        content=wav() if data is None else data,
        headers=AUDIO | extra,
    )


def test_capabilities_name_the_languages(client: TestClient) -> None:
    body = client.get("/api/voice").json()
    assert body == {
        "languages": ["hi", "mr"],
        "beta_languages": ["gu", "kn", "kok", "ml"],
        "max_seconds": 30,
    }


def test_capabilities_are_empty_without_the_libraries(model: FakeModel) -> None:
    route.PER_MINUTE.clear()
    client = serve(model, installed=False)
    body = client.get("/api/voice").json()
    assert body["languages"] == [] and body["beta_languages"] == []
    response = send(client)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "VOICE_UNAVAILABLE"
    app.dependency_overrides.clear()


def test_silence_is_not_sent_to_the_model(client: TestClient, model: FakeModel) -> None:
    response = send(client, data=wav(fill=0))
    assert response.json() == {"language": "mr", "text": ""}
    assert model.calls == []


def test_a_recording_comes_back_as_text(client: TestClient, model: FakeModel) -> None:
    response = send(client)
    assert response.status_code == 200
    assert response.json() == {"language": "mr", "text": SPOKEN}
    assert model.calls == ["mr"]
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("language", ["en", "", "auto", "xx", "../hi"])
def test_other_languages_are_refused(
    client: TestClient, model: FakeModel, language: str
) -> None:
    response = send(client, language)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert model.calls == []


@pytest.mark.parametrize(
    "data",
    [b"", b"junk", wav(31), wav(rate=8000), bytes(MAX_AUDIO_BYTES + 1)],
    ids=["empty", "junk", "too long", "wrong rate", "too large"],
)
def test_bad_audio_is_refused(
    client: TestClient, model: FakeModel, data: bytes
) -> None:
    response = send(client, data=data)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert model.calls == []


def test_only_a_wav_content_type_is_read(client: TestClient) -> None:
    # A plain cross-site form post cannot set this type without a CORS preflight.
    response = send(client, **{"Content-Type": "text/plain"})
    assert response.status_code == 422


def test_a_body_with_no_stated_length_is_refused(client: TestClient) -> None:
    response = client.post(
        PATH, params={"language": "hi"}, content=iter([wav()]), headers=AUDIO
    )
    assert response.status_code == 422


def test_other_paths_keep_the_small_body_limit(client: TestClient) -> None:
    response = client.post("/api/chat", json={"message": "x" * 100_000})
    assert response.status_code == 422
    assert "too large" in response.json()["error"]["message"]


def test_eleventh_recording_in_a_minute_is_limited(client: TestClient) -> None:
    codes = [send(client).status_code for _ in range(11)]
    assert codes == [200] * 10 + [429]


def test_another_origin_is_not_allowed(client: TestClient) -> None:
    preflight = client.options(
        PATH,
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in preflight.headers


def test_what_was_said_is_never_logged(
    client: TestClient, model: FakeModel, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    send(client)
    assert SPOKEN not in caplog.text
    model.reply = RuntimeError("secret words")
    response = send(client)
    assert response.status_code == 500
    assert "secret" not in response.text and "secret" not in caplog.text
    assert "RuntimeError" in caplog.text

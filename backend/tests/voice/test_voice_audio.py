"""What the voice endpoint accepts as a recording."""

import io
import wave

import pytest

from app.features.voice.audio import (
    MAX_AUDIO_BYTES,
    MAX_SECONDS,
    MIN_SECONDS,
    BadAudio,
    read_wav,
)


def wav(
    seconds: float = 1.0,
    rate: int = 16000,
    channels: int = 1,
    width: int = 2,
    fill: int = 16,
):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as file:
        file.setnchannels(channels)
        file.setsampwidth(width)
        file.setframerate(rate)
        file.writeframes(bytes([fill]) * (int(seconds * rate) * channels * width))
    return buffer.getvalue()


def test_reads_the_samples_of_a_16k_mono_wav() -> None:
    assert len(read_wav(wav(1.0))) == 16000 * 2


def test_the_longest_recording_fits_inside_the_byte_limit() -> None:
    data = wav(MAX_SECONDS)
    assert len(data) <= MAX_AUDIO_BYTES
    assert len(read_wav(data)) == MAX_SECONDS * 16000 * 2


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"not audio at all",
        b"RIFF\x00\x00\x00\x00WAVE",
        wav(rate=44100),
        wav(channels=2),
        wav(width=1),
        wav(MIN_SECONDS / 2),
        wav(MAX_SECONDS + 1),
        wav(1.0)[:-1],  # half a sample at the end
    ],
)
def test_anything_else_is_refused(data: bytes) -> None:
    with pytest.raises(BadAudio):
        read_wav(data)


def test_a_header_that_promises_more_than_it_holds_is_measured_by_its_bytes() -> None:
    with pytest.raises(BadAudio):
        read_wav(wav(1.0)[:100])

"""Check a recording and take out its samples. Nothing is written to disk.

The browser sends 16 kHz, mono, 16-bit WAV, so no audio tool is needed here.
"""

import io
import struct
import sys
import wave
from array import array

SAMPLE_RATE = 16_000
BYTES_PER_SECOND = SAMPLE_RATE * 2  # one channel, two bytes a sample
MIN_SECONDS = 0.5
MAX_SECONDS = 30
# The longest recording plus room for the WAV header.
MAX_AUDIO_BYTES = MAX_SECONDS * BYTES_PER_SECOND + 4096
# The loudest sample of a silent clip stays under this, out of 32767.
SILENCE_PEAK = 200


class BadAudio(ValueError):
    """The bytes are not a recording we accept."""


def read_wav(data: bytes) -> bytes:
    """The raw samples of an accepted WAV file."""
    try:
        with wave.open(io.BytesIO(data), "rb") as file:
            shape = (file.getnchannels(), file.getsampwidth(), file.getframerate())
            if shape != (1, 2, SAMPLE_RATE):
                raise BadAudio("Send 16 kHz mono 16-bit WAV.")
            pcm = file.readframes(file.getnframes())
    except (wave.Error, EOFError, RuntimeError, struct.error):
        raise BadAudio("This is not a WAV file.") from None
    # Length is measured from the bytes that arrived, not from the header.
    seconds = len(pcm) / BYTES_PER_SECOND
    if len(pcm) % 2 or not MIN_SECONDS <= seconds <= MAX_SECONDS:
        raise BadAudio(f"Record between half a second and {MAX_SECONDS} seconds.")
    return pcm


def is_silent(pcm: bytes) -> bool:
    """The model can invent a letter from silence, so silence is not sent to it."""
    samples = array("h", pcm)
    if sys.byteorder == "big":
        samples.byteswap()
    return max(map(abs, samples), default=0) < SILENCE_PEAK

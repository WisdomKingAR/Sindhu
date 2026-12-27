"""The speech output model, run as its own process from .venv-tts.

It needs an older transformers than voice input, so it cannot share the app's
environment. Ending the process also gives all its memory back.

    python -I worker.py <model folder> [<voice tokenizer folder>]

One job per line on stdin: {"text": ..., "description": ...}. Each reply is framed:
4 bytes of length, then the bytes. First a JSON header, then, if the header says
"ok", the WAV. Nothing is written to disk and no text is printed.

This file imports nothing from the app.
"""

import io
import json
import os
import struct
import sys
import types
import wave

SEED = 0  # the same sentence is read the same way each time
CUT_OFF_SECONDS = 29  # the model cannot make more than about 30 seconds


def _stand_in_for_dac() -> None:
    """parler_tts imports a second audio codec that this model never uses."""
    package, module = types.ModuleType("dac"), types.ModuleType("dac.model")
    module.DAC = None
    package.model = module
    sys.modules.update({"dac": package, "dac.model": module})


def _wav(samples, rate: int) -> bytes:
    pcm = (samples.clamp(-1, 1) * 32767).short().numpy().tobytes()
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes(pcm)
    return buffer.getvalue()


def load(model_folder: str, voice_folder: str):
    _stand_in_for_dac()

    import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_folder, local_files_only=True)
    describer = None
    if voice_folder:
        describer = AutoTokenizer.from_pretrained(voice_folder, local_files_only=True)
    model = ParlerTTSForConditionalGeneration.from_pretrained(
        model_folder, local_files_only=True
    )
    model.eval()
    end = model.config.text_encoder.eos_token_id

    def speak(text: str, description: str) -> bytes:
        if describer:
            voice = describer(description, return_tensors="pt").input_ids
        else:
            # An empty description is only the end mark: no particular voice.
            voice = torch.tensor([[end]])
        prompt = tokenizer(text, return_tensors="pt")
        torch.manual_seed(SEED)
        with torch.inference_mode():
            audio = model.generate(
                input_ids=voice,
                attention_mask=torch.ones_like(voice),
                prompt_input_ids=prompt.input_ids,
                prompt_attention_mask=prompt.attention_mask,
            )
        samples, rate = audio.squeeze(), model.config.sampling_rate
        # At its length cap the model just stops, leaving the end unsaid.
        if len(samples) >= rate * CUT_OFF_SECONDS:
            raise RuntimeError("cut off")
        return _wav(samples, rate)

    return speak


def main(model_folder: str, voice_folder: str = "") -> None:
    # Replies go out on a private copy of stdout. Anything a library prints to
    # stdout goes to stderr, which the app throws away.
    out = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)

    def send(data: bytes) -> None:
        out.write(struct.pack(">I", len(data)) + data)
        out.flush()

    def header(**fields: object) -> None:
        send(json.dumps(fields).encode())

    try:
        speak = load(model_folder, voice_folder)
    except Exception as error:  # noqa: BLE001 - only its type leaves this process
        header(ok=False, error=type(error).__name__)
        return
    header(ok=True)
    for line in sys.stdin.buffer:
        try:
            job = json.loads(line)
            audio = speak(job["text"], job["description"])
        except Exception as error:  # noqa: BLE001
            header(ok=False, error=type(error).__name__)
            continue
        header(ok=True)
        send(audio)


if __name__ == "__main__":
    main(*sys.argv[1:3])

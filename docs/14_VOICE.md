# 14. Voice input

Speech to text for the question box. Speech accuracy is **not measured**. Do not claim any.

## What it does
1. The browser records, then converts to 16 kHz mono WAV itself (no ffmpeg).
2. `POST /api/voice/transcribe?language=hi` with the WAV as the body (`Content-Type: audio/wav`).
3. The text goes into the question box. The person corrects it and presses Send. It is never sent for them.

`GET /api/voice` lists the languages: `hi`, `mr`, and as beta `gu`, `kn`, `kok`, `ml`. Both lists are
empty when the libraries or the model are missing, and then no microphone is shown. The model has
no English. The spoken language is the answer language, or the screen language when that is Auto.

The beta languages are offered for voice only if the answer menu offers them, which it does when
the translation model is set up (docs/15). Without it the microphone appears for Hindi and Marathi only.

## Model
| | |
|---|---|
| Name | `ai4bharat/indic-conformer-600m-multilingual` |
| Licence | MIT (model card). The repository is gated: accept its terms and log in |
| Commit | `2a77d305038dfc502fd9464e7d028b90381976cb` |
| Size | about 2.6 GB |

## Set up (from `backend/`)
```bash
uv pip install -r requirements-voice.txt
python -m app.features.voice.download
```
`VOICE_INPUT=false` switches it off. `VOICE_DECODING=rnnt` uses the other decoder.

## Why loading it is safe enough
The model runs its own Python code (`model_onnx.py`). It was read before first use: it loads the
files in the model folder and decodes. The app checks the file's SHA-256 before every load, never
downloads while running, and builds the class from the local folder, because the model's
`from_pretrained()` ignores the pinned commit and goes online. `preprocessor.ts` also carries code;
it was read and is tensor maths only. To move to a new commit, read the new code first, then change
`REVISION` and `CODE_SHA256` in `recognizer.py`.

## Limits
- 0.5 to 30 seconds, about 1 MB. 10 recordings a minute per address. One is transcribed at a time.
- Nothing is stored. Audio and text are never logged.

## Measured on the team laptop (i3-1215U, 16 GB, no GPU), 27 Dec 2026
Test audio was made by a Windows Hindi voice (Microsoft Kalpana), **not by a person**. It shows that
the pipeline runs and how long it takes. It says nothing about how well real speech is understood.

| | CTC (default) | RNNT |
|---|---|---|
| Time per second of audio, 3 to 4 s clips | 0.7 to 1.1 s | 1.2 to 1.9 s |
| Time per second of audio, 13.5 s clip | 0.4 s | 0.8 to 1.0 s |
| 30 s of audio | 10.5 s | 20 s |
| 2 s of silence | returns a stray letter | returns nothing |

- Loading libraries took 30 to 35 s and the model 25 to 41 s. Both happen on the first recording
  after a start, so that one takes over a minute. Before a demo, record once to warm it up.
- The very first clip after loading took 12 to 14 s, later ones 2 to 4 s.
- Memory: the process held about 2.8 GB at peak.

## Not tested
- Speech from a person, in any language. Noise, accents, place names, phone microphones.
- Real Marathi audio. Only the Marathi code path was run, on Hindi audio.
- Gujarati, Kannada, Konkani, Malayalam.
- Firefox and Safari recording. The browser check used a Chromium pane with a fed-in audio clip,
  not a physical microphone.
- Linux or a server. `pip-audit` on the voice libraries.
- A Hindi or Marathi speaker has not read the new screen text.

## Later
`docs/02` section 2a also plans larger Bodhan models on a GPU. The model card itself now recommends
Bodhan's Indic-Transcribe over this one. Neither has been tried.

A silent clip (loudest sample under 200 of 32767) is answered with empty text and never reaches the model, which can otherwise invent a letter.

## Bodhan on Kaggle (tried, not connected)

`kaggle/bodhan_stt.ipynb` runs `bodhan-ai/indic-transcribe-core` on a Kaggle GPU. On 27 Dec 2026 one
5.3 s Hindi sentence from one speaker came back word for word on both models: Bodhan in 3.4 s on a
T4, IndicConformer in 13 to 23 s on the laptop just after a start. One sentence says nothing about
accuracy. The demo uses the laptop model, because calling Kaggle would need a tunnel and a live
session.

# 15. Beta language answers and read aloud

**Nothing here has been checked by a speaker of the language.** Do not claim any translation or
speech quality. Gujarati, Kannada, Konkani and Malayalam stay marked beta.

Both features are optional. Without their libraries and models the app runs as before and shows no
new controls.

## Answers in Gujarati, Kannada, Konkani and Malayalam
The answer is made in English by the usual code. Then:
1. Code replaces every number (with its unit), place name and result list with `<ID1>`, `<ID2>` ...
2. The model translates the sentence around them.
3. Code puts the values back. If one placeholder is missing, repeated, changed or moved past
   another, or a new digit appears, the whole translation is dropped and the English is shown
   with a warning.

A good translation is shown **above the English**, with a warning that it is machine translated and
unchecked. So the reader can always see the answer the data gave.

The model cannot write `>`, so it returns `<ID1` without it. Only that difference is accepted.

These checks keep every figure whole and in order. **They cannot tell whether the words around a
figure are right.** That is why the English stays on screen.

## Questions in Gujarati, Kannada and Malayalam
No model is used. Code finds place names we hold and rewrites only the name in English
(`features/places/native.py`). Konkani is written in Devanagari, which the place scan already reads.

We first tried translating the whole question with the Indian-to-English IndicTrans2 model. On seven
questions written with an AI tool, and sent to the real planner:

| Sent to the planner | Planned correctly |
|---|---|
| The question as typed | 1 of 7 |
| Translated to English | 3 of 7 |
| Only the place name rewritten | 7 of 7 |

So the name rewrite is used and that second model is not. Seven questions are far too few to claim
accuracy. They only decided between the two methods.

## Read aloud
A button under an answer, in any of the seven languages. It makes the audio only when pressed, on
this computer, and never plays by itself. For a beta answer only the translated line is read.

**It is off by default, and should not be shown yet.** Two reasons, both measured below:
- Some figures were spoken wrongly or not at all.
- It is too slow for a live demo.

`SPEECH_OUTPUT=true` in `.env` turns it on for testing.

The speech model is never given digits. Code writes every number and unit as words first
(`features/speech/text.py`), using `indic-numtowords`, and refuses to speak if a digit is left.
That library reads Kannada wrongly (83 as 82, and 110, 120 ... 190 as the same words), so Kannada
numbers above 99 are built by our code from its smaller words. A test checks that different numbers
get different words. It cannot check that the words are right.

## Models
| | Translation | Speech |
|---|---|---|
| Name | `ai4bharat/indictrans2-en-indic-dist-200M` | `ai4bharat/indic-parler-tts` |
| Licence (model card) | MIT | Apache 2.0 |
| Commit | `2cfd0a20057756d756bf3e53528f492afc52f91a` | `660bc53c64ae83150613264111708a0465211237` |
| Size | about 1.1 GB | about 3.8 GB |

Both are gated: accept the terms on Hugging Face and log in.

`ai4bharat/indictrans2-indic-en-dist-200M` (commit `d66a2122ad6d28184f3dc3797b652bd80ae3f65f`,
about 0.9 GB) was downloaded for the question test above. The app does not use it, so it can be
deleted from the Hugging Face cache.

## Set up (from `backend/`)
```bash
uv pip install -r requirements-language.txt
python -m app.features.translate.download

uv venv --python 3.12 .venv-tts
uv pip install --python .venv-tts --no-deps -r requirements-tts.txt
python -m app.features.speech.download
```
The speech model needs an older `transformers` than voice input, so it has its own environment and
runs as a separate process. `--no-deps` leaves out an audio codec package this model never uses.
Read aloud also needs `requirements-language.txt`, which writes the numbers as words.
`TRANSLATION=false` switches translation off. Read aloud is off unless `SPEECH_OUTPUT=true`.

**Optional voice control, not downloaded.** The model takes a description of the speaker, read by a
second tokenizer (`google/flan-t5-large`, tokenizer files only, about 3 MB). Without it the speaker
is not chosen: the voice may differ between languages and sentences.
`python -m app.features.speech.download --voice-tokenizer` fetches it.

## Why loading them is safe enough
- **Translation** runs Python files from the model repository. All three were read: they build the
  network and tokenizer from the files beside them, with no network or subprocess use. Their
  SHA-256 is checked before every load.
- **Speech** has no code in its model repository. It uses the `parler_tts` library at commit
  `d108732cd57788ec86bc857d99a6cabd66663d68`. Its smaller files were read.
  `modeling_parler_tts.py` (about 3700 lines) was **searched for file, network and process calls,
  and its loading path read, but not read line by line.**
- Nothing is downloaded while the app runs. The speech process gets no environment variable that
  looks like a key or token.

## Limits
- One translation and one speech job at a time. 5 read aloud requests a minute per address.
- At most 600 characters of answer and 300 characters once figures are words. Long lists are
  refused. The model cannot make more than about 30 seconds of audio.
- No answer text or audio is logged or written to disk by the server.

## Memory
16 GB in the laptop. Each model loads on first use. Loading the speech model drops the voice input
and translation models first, loading voice input ends the speech process, and an idle speech
process is ended after 10 minutes. A model that is busy is not dropped, so for a while both can be
in memory.

## Measured on the team laptop (i3-1215U, 16 GB, no GPU), 27 Dec 2026
Python and the models ran with network connections blocked; none was attempted.

### Translation
- Loading took 8 to 15 s. After that 1 to 2 s an answer, up to 6 s for the first.
- Memory: about 1.3 GB at peak.
- 32 real answers (8 kinds of answer in 4 languages): **24 translated, 8 left in English.**
  The 8 were the taluka counts and the ocean profile in each language, where the translation
  moved one value past another. This counts answers that passed the checks, not answers that are
  well translated.

### Speech
| | |
|---|---|
| Loading the model | 24 s |
| Time to make 8 s of audio | 99 s (6 threads), 91 s (8 threads), 86 s (int8 weights) |
| Five sentences in five languages | 83 to 124 s each, for 7 to 10 s of audio |
| Memory of the speech process | 6.2 GB resident at peak, 8.7 GB committed |

int8 and more threads gained too little to be worth it.

One sentence with a year and a percentage was made in each language and transcribed by the voice
input model, with both of its decoders. **This is a machine listening to a machine, not a check by
a person.**

| Language | Figures heard |
|---|---|
| Gujarati | year and percentage correct |
| Malayalam | year and percentage correct |
| Kannada | 135 correct. 2024 heard as 2074. The last decimal digit was not heard |
| Hindi | the percentage was garbled and the word for percent lost |
| Marathi | the percentage was not heard at all, and the year was wrong |

A likely cause is the missing voice tokenizer (see Set up): the model then gets no description of
the speaker. **This is an inference and has not been tested.** Before turning the feature on:
fetch the tokenizer, repeat this check, and have a speaker of each language listen.

## Not tested
- No speaker has read any translation, listened to any audio, or checked the Hindi and Marathi
  screen text for the new button.
- The case endings used to find place names in Gujarati, Kannada and Malayalam, and the unit words
  used in speech, were written with an AI tool.
- Konkani audio. Long answers read aloud. Firefox and Safari playback.
- Linux or a server. `pip-audit` on either set of libraries.

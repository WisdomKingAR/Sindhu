"""The speech output model and the library that runs it.

The model repository holds no code. The parler_tts library is installed from one
commit of huggingface/parler-tts (requirements-tts.txt).
"""

REPO = "ai4bharat/indic-parler-tts"
REVISION = "660bc53c64ae83150613264111708a0465211237"
FILES = (
    "config.json",
    "generation_config.json",
    "preprocessor_config.json",
    "special_tokens_map.json",
    "tokenizer_config.json",
    "tokenizer.json",
    "tokenizer.model",
    "model.safetensors",
)

# The model's config names a second tokenizer, for the sentence that describes the
# voice. It comes from another repository, so it is downloaded only when asked for.
# Without it the description is left empty and the voice is not fixed (docs/15).
VOICE_REPO = "google/flan-t5-large"
VOICE_REVISION = "0613663d0d48ea86ba8cb3d7a44f0f65dc596a2a"
VOICE_FILES = (
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "spiece.model",
)

"""Download the speech output model once, at the pinned commit. About 3.8 GB.

Run from backend/:  python -m app.features.speech.download

Add --voice-tokenizer to also fetch the small tokenizer (about 3 MB, from
google/flan-t5-large) that lets the model be told which voice to use. This is the
only place that goes online for these files.
"""

import sys

from huggingface_hub import snapshot_download

from app.features.speech import pinned


def main() -> None:
    folder = snapshot_download(
        pinned.REPO,
        revision=pinned.REVISION,
        allow_patterns=[*pinned.FILES, "README.md"],
    )
    print("Speech output model ready in", folder)
    if "--voice-tokenizer" in sys.argv[1:]:
        folder = snapshot_download(
            pinned.VOICE_REPO,
            revision=pinned.VOICE_REVISION,
            allow_patterns=list(pinned.VOICE_FILES),
        )
        print("Voice tokenizer ready in", folder)


if __name__ == "__main__":
    main()

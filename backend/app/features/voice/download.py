"""Download the speech model once, at the pinned commit. About 2.6 GB.

Run from backend/:  python -m app.features.voice.download

The model is gated: accept its terms on Hugging Face and log in with
`huggingface-cli login` first. This is the only place that goes online for it.
"""

from huggingface_hub import snapshot_download

from app.features.voice.recognizer import CODE_FILE, REPO, REVISION


def main() -> None:
    folder = snapshot_download(
        REPO,
        revision=REVISION,
        # The repository's other two Python files are not used.
        allow_patterns=[CODE_FILE, "config.json", "README.md", "assets/*"],
    )
    print("Speech model ready in", folder)


if __name__ == "__main__":
    main()

"""Download the translation model once, at the pinned commit. About 1.1 GB.

Run from backend/:  python -m app.features.translate.download

The model is gated: accept its terms on Hugging Face and log in first. This is the
only place that goes online for it.
"""

from huggingface_hub import snapshot_download

from app.features.translate import pinned


def main() -> None:
    folder = snapshot_download(
        pinned.REPO,
        revision=pinned.REVISION,
        allow_patterns=[*pinned.CODE_SHA256, *pinned.FILES, "README.md", "LICENSE"],
    )
    print("Translation model ready in", folder)


if __name__ == "__main__":
    main()

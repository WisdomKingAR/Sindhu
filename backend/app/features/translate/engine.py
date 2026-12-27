"""Run the IndicTrans2 model: check its code, load it from disk, translate.

The model's code is imported straight from the downloaded folder after its hashes
match, so the reviewed files are the ones that run. Nothing is downloaded here.
"""

import hashlib
import importlib
import importlib.util
import re
import sys
import types
from collections.abc import Callable
from pathlib import Path

from app.core.scripts import from_devanagari
from app.features.translate import pinned

TAGS = {"gu": "guj_Gujr", "kn": "kan_Knda", "kok": "gom_Deva", "ml": "mal_Mlym"}
ENGLISH = "eng_Latn"
# The model allows 256 pieces. Past this a sentence is not attempted.
MAX_PIECES = 200
PROTECTED = [r"<ID\d+>"]

# (English sentences, language) gives one translation each, or None if one is long.
Run = Callable[[list[str], str], list[str] | None]


class Unavailable(Exception):
    """Translation cannot be used on this machine."""


def find_model() -> Path | None:
    """The downloaded folder of the pinned commit. Never goes online."""
    try:
        from huggingface_hub import snapshot_download

        folder = Path(
            snapshot_download(
                pinned.REPO, revision=pinned.REVISION, local_files_only=True
            )
        )
    except Exception:  # noqa: BLE001 - not installed or not downloaded
        return None
    needed = (*pinned.CODE_SHA256, *pinned.FILES)
    return folder if all((folder / name).is_file() for name in needed) else None


def check_code(folder: Path) -> None:
    for name, expected in pinned.CODE_SHA256.items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != expected:
            raise Unavailable("The model code is not the reviewed version.")


def _import_code(folder: Path) -> dict[str, types.ModuleType]:
    """Make the folder a package, so the files can import each other."""
    package = f"indictrans_{pinned.REVISION[:12]}"
    if package not in sys.modules:
        spec = importlib.util.spec_from_loader(package, None, is_package=True)
        module = importlib.util.module_from_spec(spec)
        module.__path__ = [str(folder)]
        sys.modules[package] = module
    return {
        name: importlib.import_module(f"{package}.{name}_indictrans")
        for name in ("configuration", "modeling", "tokenization")
    }


def prepare(sentence: str) -> str:
    """English the way the model was trained to read it: split into words."""
    from sacremoses import MosesPunctNormalizer, MosesTokenizer

    sentence = MosesPunctNormalizer(lang="en").normalize(sentence)
    return MosesTokenizer(lang="en").tokenize(
        sentence, escape=False, return_str=True, protected_patterns=PROTECTED
    )


def finish(sentence: str, language: str, asked: str) -> str:
    """Undo the spacing around punctuation, and write the right script."""
    sentence = re.sub(r"\s+([.,!?;:)%।])", r"\1", sentence)
    sentence = re.sub(r"\(\s+", "(", sentence)
    if ":" in asked:  # the model writes a visarga where we had a colon
        sentence = re.sub(r"ः(?=\s|$)", ":", sentence)
    return from_devanagari(sentence.strip(), language)


def load_model(folder: Path) -> Run:
    check_code(folder)

    import torch

    code = _import_code(folder)
    config = code["configuration"].IndicTransConfig.from_pretrained(
        folder, local_files_only=True
    )
    tokenizer = code["tokenization"].IndicTransTokenizer.from_pretrained(
        folder, local_files_only=True
    )
    network = code["modeling"].IndicTransForConditionalGeneration.from_pretrained(
        folder, config=config, local_files_only=True, use_safetensors=True
    )
    network.eval()
    # The model's code is older than transformers' cache objects and expects the
    # plain tuples. This asks generate() for those, without editing reviewed files.
    network._supports_default_dynamic_cache = lambda: False

    def run(sentences: list[str], language: str) -> list[str] | None:
        tagged = [f"{ENGLISH} {TAGS[language]} {prepare(s)}" for s in sentences]
        batch = tokenizer(tagged, padding=True, return_tensors="pt")
        if batch["input_ids"].shape[1] > MAX_PIECES:
            return None
        with torch.inference_mode():
            output = network.generate(
                **batch, max_new_tokens=MAX_PIECES, num_beams=1, do_sample=False
            )
        decoded = tokenizer.batch_decode(output, skip_special_tokens=True)
        pairs = zip(decoded, sentences, strict=True)
        return [finish(text, language, asked) for text, asked in pairs]

    return run

"""Translate an English answer, around the placeholders."""

import importlib.util
import logging
import re
from collections.abc import Callable, Iterable
from pathlib import Path
from threading import Lock

from app.features.translate.engine import Run, Unavailable, find_model, load_model
from app.features.translate.placeholders import mask, restore

# Not checked by a speaker.
LANGUAGES = ("gu", "kn", "kok", "ml")
LIBRARIES = ("torch", "transformers", "sentencepiece", "sacremoses", "huggingface_hub")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")

logger = logging.getLogger(__name__)


def libraries_installed() -> bool:
    return all(importlib.util.find_spec(name) is not None for name in LIBRARIES)


class Translator:
    """One model, loaded on first use. One translation at a time."""

    def __init__(
        self,
        *,
        enabled: bool,
        configured: Iterable[str] = LANGUAGES,
        find: Callable[[], Path | None] = find_model,
        load: Callable[[Path], Run] = load_model,
        libraries: Callable[[], bool] = libraries_installed,
        before_load: Callable[[], None] = lambda: None,
    ) -> None:
        self._enabled = enabled
        wanted = set(configured)
        self._configured = [c for c in LANGUAGES if c in wanted]
        self._find = find
        self._load = load
        self._libraries = libraries
        self._before_load = before_load
        self._translate: Run | None = None
        self._broken = False
        self._lock = Lock()

    def languages(self) -> list[str]:
        """The beta languages worth offering. Loads nothing."""
        if not self._enabled or self._broken or not self._libraries():
            return []
        if self._translate is None and self._find() is None:
            return []
        return list(self._configured)

    def answer(self, text: str, language: str, names: Iterable[str]) -> str | None:
        """The English sentences in `language`, with our figures and names.

        None when it cannot be done safely, and the caller keeps the English.
        """
        if language not in self._configured:
            return None
        names = list(names)
        masked = [mask(part, names) for part in SENTENCE_END.split(text.strip())]
        with self._lock:
            try:
                out = self._get()([m.text for m in masked], language)
            except Exception as error:  # noqa: BLE001 - the answer is still shown
                # The message can repeat the text, so only the type is logged.
                logger.error("Translation failed: %s", type(error).__name__)
                return None
        if out is None:
            return None
        parts = [restore(t, m.values) for t, m in zip(out, masked, strict=True)]
        return None if None in parts else " ".join(parts)

    def _get(self) -> Run:
        if self._translate is None:
            folder = self._find() if self.languages() else None
            if folder is None:
                raise Unavailable
            self._before_load()
            try:
                self._translate = self._load(folder)
            except Exception:
                self._broken = True
                raise
        return self._translate

    def release(self) -> None:
        """Drop the model unless it is translating."""
        if not self._lock.acquire(blocking=False):
            return
        try:
            self._translate = None
        finally:
            self._lock.release()

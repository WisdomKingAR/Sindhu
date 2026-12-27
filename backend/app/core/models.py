"""Which large models are in memory, so one can make room for another.

The laptop has 16 GB. Each feature that holds a model registers a function that
drops it. The function must do nothing if its model is busy.
"""

import gc
from collections.abc import Callable

_releases: dict[str, Callable[[], None]] = {}


def register(name: str, release: Callable[[], None]) -> None:
    _releases[name] = release


def free(*names: str) -> None:
    """Drop these models if they are loaded and idle."""
    for name in names:
        if release := _releases.get(name):
            release()
    gc.collect()

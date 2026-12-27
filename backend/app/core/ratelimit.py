"""Count requests in a sliding time window. In memory, for one process."""

import time
from collections import deque
from threading import Lock

from app.core.cache import LruCache


class SlidingWindow:
    def __init__(self, limit: int, seconds: float, keys: int = 1000) -> None:
        self.limit = limit
        self.seconds = seconds
        self._hits: LruCache[deque[float]] = LruCache(keys)
        self._lock = Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            hits = self._hits.get(key) or deque()
            while hits and now - hits[0] >= self.seconds:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(now)
            self._hits.put(key, hits)
            return True

    def clear(self) -> None:
        self._hits.clear()

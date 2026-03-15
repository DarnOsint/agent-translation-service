"""
TranslationCache — thread-safe in-memory LRU-style cache for translations.
"""

from __future__ import annotations

import threading
from collections import OrderedDict
from typing import Optional


class TranslationCache:
    """
    A simple in-memory translation cache with hit/miss statistics.

    Parameters
    ----------
    max_size:
        Maximum number of entries to hold before the oldest entry is evicted.
        Defaults to 1000.
    """

    def __init__(self, max_size: int = 1000) -> None:
        if max_size < 1:
            raise ValueError("max_size must be at least 1")
        self._max_size = max_size
        self._store: OrderedDict[str, str] = OrderedDict()
        self._hits = 0
        self._misses = 0
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _make_key(text: str, target_lang: str) -> str:
        return f"{target_lang}::{text}"

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get(self, text: str, target_lang: str) -> Optional[str]:
        """
        Return the cached translation for *text* -> *target_lang*, or None.

        A cache hit moves the entry to the end (most-recently-used position).
        """
        key = self._make_key(text, target_lang)
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
                self._hits += 1
                return self._store[key]
            self._misses += 1
            return None

    def set(self, text: str, target_lang: str, translation: str) -> None:
        """
        Store a translation in the cache.

        If *text* -> *target_lang* already exists it is updated and moved to
        the most-recently-used position.  When the cache is full the oldest
        entry is evicted.
        """
        key = self._make_key(text, target_lang)
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
                self._store[key] = translation
            else:
                if len(self._store) >= self._max_size:
                    self._store.popitem(last=False)  # evict oldest
                self._store[key] = translation

    def get_stats(self) -> dict:
        """
        Return cache statistics.

        Returns
        -------
        dict with keys:
            hits      – number of cache hits
            misses    – number of cache misses
            size      – current number of entries
            max_size  – configured maximum size
            hit_rate  – float 0.0–1.0 (0.0 when no requests yet)
        """
        with self._lock:
            total = self._hits + self._misses
            hit_rate = self._hits / total if total > 0 else 0.0
            return {
                "hits": self._hits,
                "misses": self._misses,
                "size": len(self._store),
                "max_size": self._max_size,
                "hit_rate": round(hit_rate, 4),
            }

    def clear(self) -> None:
        """Flush all cached entries and reset statistics."""
        with self._lock:
            self._store.clear()
            self._hits = 0
            self._misses = 0

    def __len__(self) -> int:
        with self._lock:
            return len(self._store)

    def __repr__(self) -> str:
        stats = self.get_stats()
        return (
            f"TranslationCache(size={stats['size']}/{stats['max_size']}, "
            f"hit_rate={stats['hit_rate']:.1%})"
        )

"""Small state helpers for asynchronous media replacement."""

from __future__ import annotations

from dataclasses import dataclass
import os


def same_media_path(left: str | None, right: str | None) -> bool:
    if not left or not right:
        return False
    return os.path.normcase(os.path.abspath(left)) == os.path.normcase(os.path.abspath(right))


@dataclass
class MediaLoadGeneration:
    generation: int = 0
    requested_path: str = ""

    def begin(self, path: str) -> int:
        self.generation += 1
        self.requested_path = path
        return self.generation

    def is_current(self, generation: int, loaded_path: str | None = None) -> bool:
        if generation != self.generation:
            return False
        if loaded_path is None:
            return True
        return same_media_path(self.requested_path, loaded_path)

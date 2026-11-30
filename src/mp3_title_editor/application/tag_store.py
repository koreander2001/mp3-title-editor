"""Application-facing contract for reading MP3 tags."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Tags:
    title: str = ""
    album: str = ""


class TagReadError(Exception):
    """An expected read failure with a user-facing reason."""


class TagStore(Protocol):
    def read(self, path: Path) -> Tags: ...

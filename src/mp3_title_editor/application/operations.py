"""Read MP3 metadata from the immediate children of a folder."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from stat import S_ISREG

from .tag_store import TagReadError, Tags, TagStore


@dataclass(frozen=True)
class Track:
    path: Path
    tags: Tags


@dataclass(frozen=True)
class ReadFailure:
    filename: str
    reason: str


@dataclass(frozen=True)
class FolderReadResult:
    tracks: tuple[Track, ...] = ()
    failures: tuple[ReadFailure, ...] = ()
    folder_error: str | None = None
    interrupted: bool = False


def read_folder(
    folder: Path, store: TagStore, progress: Callable[[int, int], None]
) -> FolderReadResult:
    try:
        candidates = sorted(
            (path for path in folder.iterdir() if path.suffix.casefold() == ".mp3"),
            key=lambda path: (path.name.casefold(), path.name),
        )
    except OSError as error:
        return FolderReadResult(
            folder_error=f"フォルダを読み込めませんでした。{error.strerror or error}"
        )

    tracks: list[Track] = []
    failures: list[ReadFailure] = []
    for completed, path in enumerate(candidates, start=1):
        try:
            if S_ISREG(path.stat().st_mode):
                tracks.append(Track(path, store.read(path)))
        except (OSError, TagReadError) as error:
            failures.append(ReadFailure(path.name, str(error)))
        except Exception:
            failures.append(ReadFailure(path.name, "予期しないエラーが発生しました。"))
            return FolderReadResult(tuple(tracks), tuple(failures), interrupted=True)
        progress(completed, len(candidates))
    return FolderReadResult(tuple(tracks), tuple(failures))

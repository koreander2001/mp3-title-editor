"""フォルダ直下にあるMP3のタグを読み取る。"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from stat import S_ISREG

from .tag_store import TagReadError, Tags, TagStore


@dataclass(frozen=True)
class Track:
    """ファイル単位の読み取り成功結果。

    Attributes
    ----------
    path : Path
        対象MP3ファイルのパス。
    tags : Tags
        読み取ったタイトルとアルバム名。
    """

    path: Path
    tags: Tags


@dataclass(frozen=True)
class ReadFailure:
    """ファイル単位の読み取り失敗。

    Attributes
    ----------
    filename : str
        読み取りに失敗したファイルの名前。
    reason : str
        画面に表示する失敗理由。
    """

    filename: str
    reason: str


@dataclass(frozen=True)
class FolderReadResult:
    """フォルダ読み取りの結果。

    Attributes
    ----------
    tracks : tuple[Track, ...]
        読み取りに成功したファイル。
    failures : tuple[ReadFailure, ...]
        ファイルごとの読み取り失敗。
    folder_error : str | None
        フォルダの列挙に失敗した理由。列挙できた場合はNone。
    interrupted : bool
        予期しない例外で処理を中断した場合はTrue。
    """

    tracks: tuple[Track, ...] = ()
    failures: tuple[ReadFailure, ...] = ()
    folder_error: str | None = None
    interrupted: bool = False


def read_folder(
    folder: Path, store: TagStore, progress: Callable[[int, int], None]
) -> FolderReadResult:
    """フォルダ直下のMP3を順に読み取る。

    Parameters
    ----------
    folder : Path
        読み取り対象のフォルダ。
    store : TagStore
        MP3のタイトルとアルバム名を取得するタグリーダー。
    progress : Callable[[int, int], None]
        処理済み件数と対象候補の総数を受け取るコールバック。

    Returns
    -------
    FolderReadResult
        読み取り成功分、失敗情報、処理の中断状態をまとめた結果。
    """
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

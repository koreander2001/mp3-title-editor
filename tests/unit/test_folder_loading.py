"""wxPythonを使わずにフォルダ読み取りと表示制御を検証する。"""

from pathlib import Path

from mp3_title_editor.application.operations import (
    FolderReadResult,
    ReadFailure,
    Track,
    read_folder,
)
from mp3_title_editor.application.tag_store import TagReadError, Tags
from mp3_title_editor.presentation.presenter import FolderPresenter


class FakeTagStore:
    def read(self, path: Path) -> Tags:
        if path.name == "b.mp3":
            raise TagReadError("破損")
        return Tags(path.stem)


def test_reads_only_top_level_mp3s_and_continues_after_failure(tmp_path: Path) -> None:
    """拡張子の大文字小文字を区別せず、サブフォルダを除外し、個別エラー後も読み取れることを確認する。

    Parameters
    ----------
    tmp_path : Path
        pytestがテストごとに用意する一時ディレクトリ。
    """
    for name in ("a.MP3", "b.mp3", "c.mp3", "ignore.txt"):
        (tmp_path / name).touch()
    nested = tmp_path / "nested.mp3"
    nested.mkdir()
    (nested / "ignored.mp3").touch()

    result = read_folder(tmp_path, FakeTagStore(), lambda done, total: None)

    assert result.tracks == (
        Track(tmp_path / "a.MP3", Tags("a")),
        Track(tmp_path / "c.mp3", Tags("c")),
    )
    assert result.failures == (ReadFailure("b.mp3", "破損"),)


def test_keeps_completed_results_after_unexpected_failure(tmp_path: Path) -> None:
    """予期しないエラーで中断すると、処理済みの結果を保持し、後続の読み取りを行わないことを確認する。

    Parameters
    ----------
    tmp_path : Path
        pytestがテストごとに用意する一時ディレクトリ。
    """
    for name in ("a.mp3", "b.mp3", "c.mp3"):
        (tmp_path / name).touch()

    class BrokenTagStore(FakeTagStore):
        def read(self, path: Path) -> Tags:
            if path.name == "b.mp3":
                raise RuntimeError("Unexpected")
            return super().read(path)

    result = read_folder(tmp_path, BrokenTagStore(), lambda done, total: None)

    assert result.interrupted
    assert result.tracks == (Track(tmp_path / "a.mp3", Tags("a")),)
    assert result.failures[0].filename == "b.mp3"


def test_reports_folder_enumeration_failure(tmp_path: Path) -> None:
    """存在しないフォルダで、フォルダ全体のエラーになることを確認する。

    Parameters
    ----------
    tmp_path : Path
        pytestがテストごとに用意する一時ディレクトリ。
    """
    result = read_folder(tmp_path / "missing", FakeTagStore(), lambda done, total: None)

    assert result.folder_error is not None
    assert not result.tracks


def test_presenter_rejects_overlapping_load_and_defers_close(tmp_path: Path) -> None:
    """読み取り中は重複実行を防ぎ、終了要求を保留することを確認する。

    Parameters
    ----------
    tmp_path : Path
        pytestがテストごとに用意する一時ディレクトリ。
    """
    from unittest.mock import Mock

    view = Mock()
    loader = Mock()
    presenter = FolderPresenter(view, loader)
    presenter.select_folder(tmp_path)
    presenter.select_folder(tmp_path / "other")
    assert not presenter.request_close()

    loader.assert_called_once()
    complete = loader.call_args.args[2]
    result = FolderReadResult(folder_error="列挙できませんでした。")
    complete(result)

    view.show_result.assert_called_once_with(tmp_path, result)
    view.close.assert_called_once_with()
    assert presenter.request_close()

"""Presenterがフォルダ選択画面に求める操作。"""

from pathlib import Path
from typing import Protocol

from ..application.operations import FolderReadResult


class FolderView(Protocol):
    """Presenterが使う表示と画面制御のインターフェースを定義する。"""

    def set_loading(self, loading: bool) -> None:
        """読み取り中の表示と操作状態を切り替える。

        Parameters
        ----------
        loading : bool
            読み取り中の場合はTrue。
        """
        ...

    def show_progress(self, completed: int, total: int) -> None:
        """読み取り進捗を表示する。

        Parameters
        ----------
        completed : int
            処理済みのファイル候補数。
        total : int
            読み取り対象のファイル候補の総数。
        """
        ...

    def show_result(self, folder: Path, result: FolderReadResult) -> None:
        """読み取り結果を画面に反映する。

        Parameters
        ----------
        folder : Path
            読み取り対象のフォルダ。
        result : FolderReadResult
            読み取り成功分と失敗情報を含む結果。
        """
        ...

    def close(self) -> None:
        """画面を閉じるよう要求する。"""
        ...

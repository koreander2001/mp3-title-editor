"""GUIスレッドでフォルダ選択と読み取り結果の表示を調整する。"""

from collections.abc import Callable
from pathlib import Path

from ..application.operations import FolderReadResult
from .view import FolderView

FolderLoader = Callable[
    [Path, Callable[[int, int], None], Callable[[FolderReadResult], None]], None
]


class FolderPresenter:
    """Viewを通じてフォルダ読み取りと終了要求を調整する。"""

    def __init__(self, view: FolderView, load_folder: FolderLoader) -> None:
        """Presenterを初期化する。

        Parameters
        ----------
        view : FolderView
            表示とウィンドウ操作を受け持つView。
        load_folder : FolderLoader
            フォルダの読み取りを開始する処理。
        """
        self._view = view
        self._load_folder = load_folder
        self._loading = False
        self._close_pending = False

    def select_folder(self, folder: Path) -> None:
        """フォルダの読み取りを開始する。

        Parameters
        ----------
        folder : Path
            読み取り対象のフォルダ。
        """
        if self._loading:
            return
        self._loading = True
        self._view.set_loading(True)

        def complete(result: FolderReadResult) -> None:
            """読み取り完了後の画面処理を行う。

            Parameters
            ----------
            result : FolderReadResult
                読み取り成功分と失敗情報を含む結果。
            """
            self._loading = False
            self._view.set_loading(False)
            self._view.show_result(folder, result)
            if self._close_pending:
                self._close_pending = False
                self._view.close()

        self._load_folder(folder, self._view.show_progress, complete)

    def request_close(self) -> bool:
        """ウィンドウを閉じられるか判定する。

        Returns
        -------
        bool
            直ちに終了できる場合はTrue。読み取り完了まで保留する場合はFalse。
        """
        if self._loading:
            self._close_pending = True
            return False
        return True

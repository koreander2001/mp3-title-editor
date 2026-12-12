"""ファイルをバックグラウンドで読み取り、結果をwxPythonへ通知する。"""

from collections.abc import Callable
from pathlib import Path
from threading import Thread

import wx

from ..application.operations import FolderReadResult, read_folder
from ..application.tag_store import TagStore


class FolderWorker:
    """フォルダ内のタグを別スレッドで読み取り、GUIスレッドに通知する。"""

    def __init__(self, store: TagStore) -> None:
        """読み取りワーカーを初期化する。

        Parameters
        ----------
        store : TagStore
            MP3のタイトルとアルバム名を取得するタグリーダー。
        """
        self._store = store

    def load(
        self,
        folder: Path,
        progress: Callable[[int, int], None],
        complete: Callable[[FolderReadResult], None],
    ) -> None:
        """バックグラウンドでフォルダ読み取りを開始する。

        Parameters
        ----------
        folder : Path
            読み取り対象のフォルダ。
        progress : Callable[[int, int], None]
            処理済み件数と対象候補の総数を受け取るコールバック。
        complete : Callable[[FolderReadResult], None]
            フォルダの読み取り結果を受け取るコールバック。
        """

        def run() -> None:
            result = read_folder(
                folder,
                self._store,
                lambda done, total: wx.CallAfter(progress, done, total),
            )
            wx.CallAfter(complete, result)

        Thread(target=run, name="mp3-folder-reader", daemon=True).start()

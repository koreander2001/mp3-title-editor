"""Run file reads off the GUI thread and post results to wxPython."""

from collections.abc import Callable
from pathlib import Path
from threading import Thread

import wx

from ..application.operations import FolderReadResult, read_folder
from ..application.tag_store import TagStore


class FolderWorker:
    def __init__(self, store: TagStore) -> None:
        self._store = store

    def load(
        self,
        folder: Path,
        progress: Callable[[int, int], None],
        complete: Callable[[FolderReadResult], None],
    ) -> None:
        def run() -> None:
            result = read_folder(
                folder,
                self._store,
                lambda done, total: wx.CallAfter(progress, done, total),
            )
            wx.CallAfter(complete, result)

        Thread(target=run, name="mp3-folder-reader", daemon=True).start()

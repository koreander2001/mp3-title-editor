"""Coordinate folder selection and display on the GUI thread."""

from collections.abc import Callable
from pathlib import Path

from ..application.operations import FolderReadResult
from .view import FolderView

FolderLoader = Callable[
    [Path, Callable[[int, int], None], Callable[[FolderReadResult], None]], None
]


class FolderPresenter:
    def __init__(self, view: FolderView, load_folder: FolderLoader) -> None:
        self._view = view
        self._load_folder = load_folder
        self._loading = False
        self._close_pending = False

    def select_folder(self, folder: Path) -> None:
        if self._loading:
            return
        self._loading = True
        self._view.set_loading(True)

        def complete(result: FolderReadResult) -> None:
            self._loading = False
            self._view.set_loading(False)
            self._view.show_result(folder, result)
            if self._close_pending:
                self._close_pending = False
                self._view.close()

        self._load_folder(folder, self._view.show_progress, complete)

    def request_close(self) -> bool:
        if self._loading:
            self._close_pending = True
            return False
        return True

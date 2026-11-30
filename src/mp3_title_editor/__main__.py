"""Launch the MP3 title editor."""

import wx

from .infrastructure.mutagen_tag_store import MutagenTagStore
from .presentation.main_window import MainWindow
from .presentation.presenter import FolderPresenter
from .presentation.worker import FolderWorker


def main() -> None:
    app = wx.App()
    window = MainWindow()
    worker = FolderWorker(MutagenTagStore())
    presenter = FolderPresenter(window, worker.load)
    window.bind_actions(presenter.select_folder, presenter.request_close)
    app.SetTopWindow(window)
    window.Show()
    app.MainLoop()


if __name__ == "__main__":
    main()

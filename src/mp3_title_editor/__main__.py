"""MP3タイトル編集アプリの起動処理。"""

import wx

from .infrastructure.mutagen_tag_store import MutagenTagStore
from .presentation.main_window import MainWindow
from .presentation.presenter import FolderPresenter
from .presentation.worker import FolderWorker


def main() -> None:
    """アプリの構成要素を接続し、GUIのイベントループを開始する。"""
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

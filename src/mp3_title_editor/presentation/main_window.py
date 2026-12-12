"""フォルダ選択とMP3タグ表示を担当するwxPythonの画面。"""

from collections.abc import Callable
from pathlib import Path

import wx
import wx.grid

from ..application.operations import FolderReadResult


class MainWindow(wx.Frame):
    """フォルダ選択、読み取り専用のタグ一覧、読み取り結果を表示する。"""

    def __init__(self) -> None:
        """フォルダ選択ボタン、タグ一覧、進捗欄、エラー欄を作成する。"""
        super().__init__(None, title="MP3タイトル編集", size=(820, 540))
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        self._choose = wx.Button(panel, label="フォルダを選択…")
        self._folder = wx.StaticText(panel, label="フォルダが選択されていません。")
        self._status = wx.StaticText(panel, label="")
        self._grid = wx.grid.Grid(panel)
        self._grid.CreateGrid(0, 3)
        for column, (label, width) in enumerate(
            (("ファイル名", 250), ("タイトル", 250), ("アルバム名", 250))
        ):
            self._grid.SetColLabelValue(column, label)
            self._grid.SetColSize(column, width)
        self._grid.EnableEditing(False)
        self._errors = wx.TextCtrl(
            panel, style=wx.TE_MULTILINE | wx.TE_READONLY, size=(-1, 100)
        )
        self._errors.Hide()

        layout.Add(self._choose, 0, wx.ALL, 8)
        layout.Add(self._folder, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        layout.Add(self._grid, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        layout.Add(self._status, 0, wx.EXPAND | wx.ALL, 8)
        layout.Add(self._errors, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        panel.SetSizer(layout)
        self._panel = panel

    def bind_actions(
        self, select_folder: Callable[[Path], None], request_close: Callable[[], bool]
    ) -> None:
        """画面操作をPresenterに接続する。

        Parameters
        ----------
        select_folder : Callable[[Path], None]
            選択を確定したフォルダのパスを受け取るコールバック。
        request_close : Callable[[], bool]
            終了を許可する場合にTrueを返すコールバック。
        """

        def choose_folder(event: wx.CommandEvent) -> None:
            with wx.DirDialog(
                self, "MP3ファイルのフォルダを選択", style=wx.DD_DIR_MUST_EXIST
            ) as dialog:
                if dialog.ShowModal() == wx.ID_OK:
                    select_folder(Path(dialog.GetPath()))

        def close_window(event: wx.CloseEvent) -> None:
            if not event.CanVeto() or request_close():
                event.Skip()
            else:
                event.Veto()

        self._choose.Bind(wx.EVT_BUTTON, choose_folder)
        self.Bind(wx.EVT_CLOSE, close_window)

    def set_loading(self, loading: bool) -> None:
        """読み取り中の表示と操作状態を切り替える。

        Parameters
        ----------
        loading : bool
            読み取り中の場合はTrue。
        """
        self._choose.Enable(not loading)
        if loading:
            self._status.SetLabel("読み込み中…")
            self._errors.Hide()
            self._panel.Layout()

    def show_progress(self, completed: int, total: int) -> None:
        """読み取り進捗を表示する。

        Parameters
        ----------
        completed : int
            処理済みのファイル候補数。
        total : int
            読み取り対象のファイル候補の総数。
        """
        if self:
            self._status.SetLabel(f"読み込み中… {completed} / {total}")

    def show_result(self, folder: Path, result: FolderReadResult) -> None:
        """読み取り結果を画面に反映する。

        Parameters
        ----------
        folder : Path
            読み取り対象のフォルダ。
        result : FolderReadResult
            読み取り成功分と失敗情報を含む結果。
        """
        if result.folder_error is not None:
            self._status.SetLabel("フォルダの読み込みに失敗しました。")
            details = result.folder_error
        else:
            self._folder.SetLabel(str(folder))
            self._replace_rows(result)
            summary = (
                f"読み取り成功 {len(result.tracks)}件 / 失敗 {len(result.failures)}件"
            )
            if result.interrupted:
                summary = f"読み込みを中断しました。{summary}"
            self._status.SetLabel(summary)
            details = "\n".join(
                f"{failure.filename} — {failure.reason}" for failure in result.failures
            )
        self._errors.ChangeValue(details)
        self._errors.Show(bool(details))
        self._panel.Layout()

    def close(self) -> None:
        """標準の終了イベントを通じてウィンドウを閉じる。"""
        self.Close()

    def _replace_rows(self, result: FolderReadResult) -> None:
        """タグ一覧を一括更新する。

        Parameters
        ----------
        result : FolderReadResult
            読み取り成功分と失敗情報を含む結果。
        """
        self._grid.BeginBatch()
        try:
            existing = self._grid.GetNumberRows()
            if existing:
                self._grid.DeleteRows(0, existing)
            if result.tracks:
                self._grid.AppendRows(len(result.tracks))
            for row, track in enumerate(result.tracks):
                self._grid.SetCellValue(row, 0, track.path.name)
                self._grid.SetCellValue(row, 1, track.tags.title)
                self._grid.SetCellValue(row, 2, track.tags.album)
        finally:
            self._grid.EndBatch()

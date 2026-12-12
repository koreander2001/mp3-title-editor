"""アプリケーション層が使うMP3タグ読み取りのインターフェース。"""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Tags:
    """MP3タグの表示データ。

    Attributes
    ----------
    title : str
        表示用のタイトル。未設定の場合は空文字列。
    album : str
        表示用のアルバム名。未設定の場合は空文字列。
    """

    title: str = ""
    album: str = ""


class TagReadError(Exception):
    """ユーザーに表示できる理由を伴う、想定内のタグ読み取りエラー。"""


class TagStore(Protocol):
    """アプリケーション層が必要とするタグ読み取り操作を定義する。"""

    def read(self, path: Path) -> Tags:
        """MP3のタグを読み取る。

        Parameters
        ----------
        path : Path
            対象MP3ファイルのパス。

        Returns
        -------
        Tags
            タイトルとアルバム名の表示値。

        Raises
        ------
        TagReadError
            非対応形式、破損、アクセス失敗などでタグを読み取れない場合。
        """
        ...

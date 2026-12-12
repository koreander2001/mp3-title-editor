"""インストール済みパッケージの起動口を検証する。"""

from importlib.metadata import distribution

from mp3_title_editor.__main__ import main


def test_installed_package_has_an_entry_point() -> None:
    """インストール済みパッケージのメタデータと起動関数を確認する。"""
    assert distribution("mp3-title-editor").metadata["Name"] == "mp3-title-editor"
    assert callable(main)

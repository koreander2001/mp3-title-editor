"""FFmpegとlibmp3lameで無音から生成したMP3の共通フィクスチャ。"""

from pathlib import Path
from shutil import copyfile

import pytest


@pytest.fixture
def untagged_mp3(tmp_path: Path) -> Path:
    """タグなしMP3のフィクスチャを用意する。

    Parameters
    ----------
    tmp_path : Path
        pytestがテストごとに用意する一時ディレクトリ。

    Returns
    -------
    Path
        テスト専用ディレクトリに複製したMP3ファイルのパス。
    """
    path = tmp_path / "sample.mp3"
    copyfile(Path(__file__).with_name("fixtures") / "silence.mp3", path)
    return path

"""Shared MP3 fixture generated from silence with FFmpeg and libmp3lame."""

from pathlib import Path
from shutil import copyfile

import pytest


@pytest.fixture
def untagged_mp3(tmp_path: Path) -> Path:
    path = tmp_path / "sample.mp3"
    copyfile(Path(__file__).with_name("fixtures") / "silence.mp3", path)
    return path

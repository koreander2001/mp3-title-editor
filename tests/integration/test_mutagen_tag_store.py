"""Read real MP3 files through the Mutagen adapter."""

from pathlib import Path
from unittest.mock import patch

import pytest
from mutagen.id3 import ID3, TALB, TIT2

from mp3_title_editor.application.tag_store import TagReadError, Tags
from mp3_title_editor.infrastructure.mutagen_tag_store import MutagenTagStore


@pytest.mark.parametrize("version", [3, 4])
def test_reads_japanese_and_preserves_literal_separator(
    untagged_mp3: Path, version: int
) -> None:
    tags = ID3()
    tags.add(TIT2(encoding=1, text=["題名 / 副題"]))
    tags.add(TALB(encoding=1, text=["アルバム"]))
    tags.save(untagged_mp3, v2_version=version)
    before = untagged_mp3.read_bytes()

    assert MutagenTagStore().read(untagged_mp3) == Tags("題名 / 副題", "アルバム")
    assert untagged_mp3.read_bytes() == before


@pytest.mark.parametrize("version", [3, 4])
def test_corrects_cp932_in_preferred_id3v2_fields(
    untagged_mp3: Path, version: int
) -> None:
    title = "トラック 1"
    album = "アルバム情報なし (2026/10/30 18:56:38)"
    tags = ID3()
    tags.add(TIT2(encoding=0, text=[title.encode("cp932").decode("latin-1")]))
    tags.add(TALB(encoding=0, text=[album.encode("cp932").decode("latin-1")]))
    tags.save(untagged_mp3, v2_version=version)
    _append_id3v1(untagged_mp3)
    before = untagged_mp3.read_bytes()

    assert MutagenTagStore().read(untagged_mp3) == Tags(title, album)
    assert untagged_mp3.read_bytes() == before


def test_untagged_and_missing_fields_are_empty(untagged_mp3: Path) -> None:
    store = MutagenTagStore()
    before = untagged_mp3.read_bytes()
    assert store.read(untagged_mp3) == Tags()
    assert untagged_mp3.read_bytes() == before

    tags = ID3()
    tags.add(TALB(encoding=3, text=["アルバム"]))
    tags.save(untagged_mp3)
    assert store.read(untagged_mp3) == Tags(album="アルバム")


def _append_id3v1(
    path: Path,
    title: bytes = b"Caf\xe9",
    album: bytes = b"Legacy album",
) -> None:
    with path.open("ab") as output:
        output.write(
            b"TAG"
            + title.ljust(30, b"\x00")
            + bytes(30)
            + album.ljust(30, b"\x00")
            + bytes(34)
            + b"\xff"
        )


def test_reads_id3v1_only(untagged_mp3: Path) -> None:
    _append_id3v1(untagged_mp3)
    before = untagged_mp3.read_bytes()

    assert MutagenTagStore().read(untagged_mp3) == Tags("Café", "Legacy album")
    assert untagged_mp3.read_bytes() == before


def test_corrects_cp932_id3v1_without_writing(untagged_mp3: Path) -> None:
    title = "日本語の楽曲タイトル"
    album = "楽曲のアルバム名です"
    _append_id3v1(untagged_mp3, title.encode("cp932"), album.encode("cp932"))
    before = untagged_mp3.read_bytes()

    assert MutagenTagStore().read(untagged_mp3) == Tags(title, album)
    assert untagged_mp3.read_bytes() == before


@pytest.mark.parametrize(
    "candidates",
    [
        [],
        [{"encoding": "cp932", "confidence": 0.19}],
        [
            {"encoding": "cp932", "confidence": 0.80},
            {"encoding": "latin-1", "confidence": 0.76},
        ],
    ],
)
def test_keeps_latin1_when_encoding_is_uncertain(
    untagged_mp3: Path, candidates: list[dict[str, str | float]]
) -> None:
    raw = "日本語の楽曲タイトル".encode("cp932")
    _append_id3v1(untagged_mp3, title=raw)

    with patch("chardet.detect_all", return_value=candidates) as detect:
        assert MutagenTagStore().read(untagged_mp3).title == raw.decode("latin-1")
    detect.assert_called_once_with(raw)


def test_keeps_latin1_when_detected_encoding_cannot_decode(untagged_mp3: Path) -> None:
    raw = b"Caf\xe9"
    _append_id3v1(untagged_mp3, title=raw)
    with patch(
        "chardet.detect_all",
        return_value=[{"encoding": "utf-8", "confidence": 1.0}],
    ):
        assert MutagenTagStore().read(untagged_mp3).title == "Café"


@pytest.mark.parametrize("version", [3, 4])
def test_prefers_id3v2_and_fills_missing_fields_from_id3v1(
    untagged_mp3: Path, version: int
) -> None:
    tags = ID3()
    tags.add(TIT2(encoding=1, text=["優先するタイトル"]))
    tags.save(untagged_mp3, v2_version=version)
    legacy_title = "日本語の楽曲タイトル".encode("cp932")
    legacy_album = "楽曲のアルバム名です"
    _append_id3v1(untagged_mp3, legacy_title, legacy_album.encode("cp932"))
    before = untagged_mp3.read_bytes()

    assert MutagenTagStore().read(untagged_mp3) == Tags(
        "優先するタイトル", legacy_album
    )
    assert untagged_mp3.read_bytes() == before


def test_reads_id3v22(untagged_mp3: Path) -> None:
    header = b"ID3\x02\x00\x00\x00\x00\x00\x08"
    frame = b"TT2\x00\x00\x02\x00A"
    before = header + frame + untagged_mp3.read_bytes()
    untagged_mp3.write_bytes(before)

    assert MutagenTagStore().read(untagged_mp3) == Tags(title="A")
    assert untagged_mp3.read_bytes() == before


@pytest.mark.parametrize("with_id3v1", [False, True])
def test_unsupported_id3_version_can_fall_back_to_id3v1(
    untagged_mp3: Path, with_id3v1: bool
) -> None:
    header = b"ID3\x05" + bytes(6)
    untagged_mp3.write_bytes(header + untagged_mp3.read_bytes())

    if with_id3v1:
        _append_id3v1(untagged_mp3)
        before = untagged_mp3.read_bytes()
        assert MutagenTagStore().read(untagged_mp3) == Tags("Café", "Legacy album")
        assert untagged_mp3.read_bytes() == before
    else:
        with pytest.raises(TagReadError, match="対応外"):
            MutagenTagStore().read(untagged_mp3)


@pytest.mark.parametrize("frame,label", [(TIT2, "タイトル"), (TALB, "アルバム名")])
def test_rejects_multiple_title_or_album_values(
    untagged_mp3: Path, frame: type[TIT2] | type[TALB], label: str
) -> None:
    tags = ID3()
    tags.add(frame(encoding=3, text=["First", "Second"]))
    tags.save(untagged_mp3)

    with pytest.raises(TagReadError, match=f"{label}に複数"):
        MutagenTagStore().read(untagged_mp3)


@pytest.mark.parametrize("payload", [b"not an MP3", b"ID3\x04\x00"])
def test_rejects_corrupt_mp3(untagged_mp3: Path, payload: bytes) -> None:
    untagged_mp3.write_bytes(payload)

    with pytest.raises(TagReadError, match="破損"):
        MutagenTagStore().read(untagged_mp3)


def test_reports_access_failure(untagged_mp3: Path) -> None:
    with (
        patch.object(Path, "open", side_effect=PermissionError(13, "Access denied")),
        pytest.raises(TagReadError, match="読み込めませんでした.*Access denied"),
    ):
        MutagenTagStore().read(untagged_mp3)

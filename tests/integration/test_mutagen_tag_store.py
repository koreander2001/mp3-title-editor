"""Mutagenアダプターを通して、実際のMP3ファイルを読み取る。"""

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
    """正しい日本語と文字列内のスラッシュを、ファイルを変更せずに取得できることを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    version : int
        テストファイルに書き込むID3v2のメジャーバージョン。
    """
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
    """ID3v2を優先し、文字コード指定が誤ったCP932の文字列が補正されることを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    version : int
        テストファイルに書き込むID3v2のメジャーバージョン。
    """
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
    """タグがない場合と項目が未設定の場合に、空文字列になることを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    """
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
    """テスト用ID3v1タグを追記する。

    Parameters
    ----------
    path : Path
        対象MP3ファイルのパス。
    title : bytes
        ID3v1のタイトル欄に格納するバイト列。
    album : bytes
        ID3v1のアルバム名欄に格納するバイト列。
    """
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
    """ID3v1のみのファイルを変更せずに読み取れることを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    """
    _append_id3v1(untagged_mp3)
    before = untagged_mp3.read_bytes()

    assert MutagenTagStore().read(untagged_mp3) == Tags("Café", "Legacy album")
    assert untagged_mp3.read_bytes() == before


def test_corrects_cp932_id3v1_without_writing(untagged_mp3: Path) -> None:
    """ID3v1のCP932文字列がメモリ上で補正されることを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    """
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
    """推定結果がない場合や確度が低い・曖昧な場合に、Latin-1の値を保持することを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    candidates : list[dict[str, str | float]]
        文字コード検出器が返す候補と確度の組み合わせ。
    """
    raw = "日本語の楽曲タイトル".encode("cp932")
    _append_id3v1(untagged_mp3, title=raw)

    with patch("chardet.detect_all", return_value=candidates) as detect:
        assert MutagenTagStore().read(untagged_mp3).title == raw.decode("latin-1")
    detect.assert_called_once_with(raw)


def test_keeps_latin1_when_detected_encoding_cannot_decode(untagged_mp3: Path) -> None:
    """推定した文字コードでデコードできない場合に、Latin-1の値を保持することを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    """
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
    """ID3v2が優先され、ID3v1から補完した値が補正されることを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    version : int
        テストファイルに書き込むID3v2のメジャーバージョン。
    """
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
    """ID3v2.2のタイトルフレームを読み取れることを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    """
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
    """対応外のID3v2があっても、読み取れるID3v1があれば受理されることを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    with_id3v1 : bool
        非対応のID3v2に加えてID3v1を付ける場合はTrue。
    """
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
    """タイトルまたはアルバム名に複数の値がある場合に読み取りエラーになることを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    frame : type[TIT2] | type[TALB]
        複数値を設定するタイトルまたはアルバム名のフレーム型。
    label : str
        エラーメッセージで確認する項目名。
    """
    tags = ID3()
    tags.add(frame(encoding=3, text=["First", "Second"]))
    tags.save(untagged_mp3)

    with pytest.raises(TagReadError, match=f"{label}に複数"):
        MutagenTagStore().read(untagged_mp3)


@pytest.mark.parametrize("payload", [b"not an MP3", b"ID3\x04\x00"])
def test_rejects_corrupt_mp3(untagged_mp3: Path, payload: bytes) -> None:
    """無効な音声データや途中で切れたタグが読み取りエラーになることを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    payload : bytes
        破損ファイルとして書き込むバイト列。
    """
    untagged_mp3.write_bytes(payload)

    with pytest.raises(TagReadError, match="破損"):
        MutagenTagStore().read(untagged_mp3)


def test_reports_access_failure(untagged_mp3: Path) -> None:
    """ファイルのアクセス拒否がタグ読み取りエラーになることを確認する。

    Parameters
    ----------
    untagged_mp3 : Path
        テスト用に複製したタグなしMP3のパス。
    """
    with (
        patch.object(Path, "open", side_effect=PermissionError(13, "Access denied")),
        pytest.raises(TagReadError, match="読み込めませんでした.*Access denied"),
    ):
        MutagenTagStore().read(untagged_mp3)

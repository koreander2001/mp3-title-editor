"""Read supported ID3 tags and validate the MP3 audio stream."""

from pathlib import Path

import chardet
from mutagen import MutagenError
from mutagen.id3 import ID3, Encoding, ID3NoHeaderError, ID3UnsupportedVersionError
from mutagen.mp3 import MPEGInfo

from ..application.tag_store import TagReadError, Tags


class MutagenTagStore:
    def read(self, path: Path) -> Tags:
        try:
            with path.open("rb") as source:
                tags = ID3()
                try:
                    tags.load(source, v2_version=3, load_v1=True)
                except ID3NoHeaderError:
                    # A tagless MP3 has empty fields once its audio is validated.
                    pass

                source.seek(0)
                audio = MPEGInfo(source)
                if audio.layer != 3:
                    raise TagReadError("MP3の音声データではありません。")
                return Tags(
                    _read_text(tags, "TIT2", "タイトル"),
                    _read_text(tags, "TALB", "アルバム名"),
                )
        except ID3UnsupportedVersionError as error:
            raise TagReadError("対応外のID3タグ形式です。") from error
        except MutagenError as error:
            raise TagReadError(
                "MP3の音声データまたはID3タグが破損しています。"
            ) from error
        except OSError as error:
            raise TagReadError(
                f"ファイルを読み込めませんでした。{error.strerror or error}"
            ) from error


def _correct_latin1_text(fallback: str) -> str:
    # chardet takes bytes. Latin-1 maps the parsed text back to its byte values.
    raw = fallback.encode("latin-1")
    if raw.isascii():
        return fallback
    candidates = chardet.detect_all(raw)
    if not candidates:
        return fallback

    best = candidates[0]
    encoding = best["encoding"]
    confidence = best["confidence"]
    # Tag fields can be short; require both a minimum score and a lead over
    # competing interpretations, allowing aliases that decode identically.
    if encoding is None or confidence < 0.20:
        return fallback
    try:
        decoded = raw.decode(encoding)
    except UnicodeError, LookupError:
        return fallback

    for alternative in candidates[1:]:
        other_encoding = alternative["encoding"]
        if other_encoding is None or confidence - alternative["confidence"] >= 0.10:
            continue
        try:
            if raw.decode(other_encoding) != decoded:
                return fallback
        except UnicodeError, LookupError:
            continue
    return decoded


def _read_text(tags: ID3, frame_id: str, label: str) -> str:
    frames = tags.getall(frame_id)
    if not frames:
        return ""
    frame = frames[0]
    values = frame.text
    if len(values) > 1:
        raise TagReadError(f"{label}に複数の値が設定されています。")
    value = values[0] if values else ""
    if frame.encoding == Encoding.LATIN1:
        return _correct_latin1_text(value)
    return value

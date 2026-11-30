"""Read supported ID3 tags and validate the MP3 audio stream."""

from pathlib import Path

from mutagen import MutagenError
from mutagen.id3 import ID3, ID3UnsupportedVersionError
from mutagen.mp3 import MPEGInfo

from ..application.tag_store import TagReadError, Tags


class MutagenTagStore:
    def read(self, path: Path) -> Tags:
        try:
            with path.open("rb") as source:
                source.seek(0, 2)
                if source.tell() >= 128:
                    source.seek(-128, 2)
                    if source.read(3) == b"TAG":
                        raise TagReadError("対応外のID3タグ形式です（ID3v1）。")
                source.seek(0)
                if source.read(3) == b"ID3":
                    source.seek(0)
                    tags = ID3(source, translate=False, load_v1=False)
                    if tags.version[:2] not in {(2, 3), (2, 4)}:
                        raise TagReadError("対応外のID3タグ形式です。")
                else:
                    tags = None

                source.seek(0)
                audio = MPEGInfo(source)
                if audio.layer != 3:
                    raise TagReadError("MP3の音声データではありません。")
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

        if tags is None:
            return Tags()
        return Tags(
            title=_read_text(tags, "TIT2", "タイトル"),
            album=_read_text(tags, "TALB", "アルバム名"),
        )


def _read_text(tags: ID3, frame_id: str, label: str) -> str:
    frames = tags.getall(frame_id)
    if not frames:
        return ""
    values = frames[0].text
    if len(values) > 1:
        raise TagReadError(f"{label}に複数の値が設定されています。")
    return values[0] if values else ""

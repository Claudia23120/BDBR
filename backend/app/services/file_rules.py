import re
from pathlib import PurePosixPath

# Extension -> MIME types we accept for it. Anything else is rejected.
MIME_BY_EXTENSION: dict[str, set[str]] = {
    "pdf": {"application/pdf"},
    "doc": {"application/msword"},
    "docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    "xls": {"application/vnd.ms-excel"},
    "xlsx": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
    "ppt": {"application/vnd.ms-powerpoint"},
    "pptx": {"application/vnd.openxmlformats-officedocument.presentationml.presentation"},
    "jpg": {"image/jpeg"},
    "jpeg": {"image/jpeg"},
    "png": {"image/png"},
    "webp": {"image/webp"},
    "gif": {"image/gif"},
    "heic": {"image/heic", "image/heif"},
}

_OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_ZIP = b"PK\x03\x04"

# How many leading bytes confirm() reads to check the real file type.
SIGNATURE_BYTES = 16


def extension_of(filename: str) -> str:
    return PurePosixPath(filename).suffix.lower().lstrip(".")


def sanitize_filename(filename: str) -> str:
    """Keep only a safe display name: no paths, no control characters, bounded length."""
    name = filename.replace("\\", "/").split("/")[-1]
    name = re.sub(r"[\x00-\x1f\x7f]", "", name).strip().strip(".")
    stem, dot, ext = name.rpartition(".")
    if not dot:
        return name[:150]
    return f"{stem[: 150 - len(ext) - 1]}.{ext}"


def signature_matches(extension: str, head: bytes) -> bool:
    """Compare the file's first bytes with what its extension claims to be."""
    if extension == "pdf":
        return head.startswith(b"%PDF")
    if extension == "png":
        return head.startswith(b"\x89PNG\r\n\x1a\n")
    if extension in ("jpg", "jpeg"):
        return head.startswith(b"\xff\xd8\xff")
    if extension == "gif":
        return head.startswith(b"GIF8")
    if extension == "webp":
        return head[:4] == b"RIFF" and head[8:12] == b"WEBP"
    if extension in ("docx", "xlsx", "pptx"):
        return head.startswith(_ZIP)
    if extension in ("doc", "xls", "ppt"):
        return head.startswith(_OLE)
    if extension == "heic":
        return head[4:8] == b"ftyp"
    return False

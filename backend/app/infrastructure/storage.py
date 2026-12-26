import json
from base64 import b64decode
from collections.abc import Iterable, Mapping
from os import SEEK_END
from pathlib import Path
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from docx.image.exceptions import InvalidImageStreamError, UnexpectedEndOfFileError
from docx.image.image import Image
from fastapi import UploadFile
from fastapi.responses import FileResponse

from app.business.errors import Invalid, Missing
from app.config import settings

MB = 1024 * 1024
MAX_SIGNATURE = 200 * 1024
SIGNATURE_PREFIX = "data:image/png;base64,"
MAGIC = {
    "pdf": b"%PDF-",
    "png": b"\x89PNG\r\n\x1a\n",
    "jpg": b"\xff\xd8\xff",
    "docx": b"PK\x03\x04",
    "xlsx": b"PK\x03\x04",
    "pptx": b"PK\x03\x04",
    "zip": b"PK\x03\x04",
}
PARTS = {
    "docx": "word/document.xml",
    "xlsx": "xl/workbook.xml",
    "pptx": "ppt/presentation.xml",
}


def extension_of(name: str | None) -> str:
    extension = Path(name or "").suffix.lower().removeprefix(".")
    return "jpg" if extension == "jpeg" else extension


def is_genuine(upload: UploadFile, kind: str) -> bool:
    upload.file.seek(0)
    head = upload.file.read(8)
    upload.file.seek(0)
    if not head.startswith(MAGIC[kind]):
        return False
    if kind not in PARTS:
        return True
    try:
        with ZipFile(upload.file) as archive:
            return PARTS[kind] in archive.namelist()
    except BadZipFile:
        return False
    finally:
        upload.file.seek(0)


def is_signature(image: str) -> bool:
    if not image.startswith(SIGNATURE_PREFIX) or len(image) > MAX_SIGNATURE * 4 // 3 + 64:
        return False
    try:
        data = b64decode(image.removeprefix(SIGNATURE_PREFIX), validate=True)
        size = Image.from_blob(data) if data.startswith(MAGIC["png"]) else None
    except (ValueError, InvalidImageStreamError, UnexpectedEndOfFileError):
        return False
    return size is not None and size.px_width > 0 and size.px_height > 0


def size_of(upload: UploadFile) -> int:
    size = upload.file.seek(0, SEEK_END)
    upload.file.seek(0)
    return size


def check(upload: UploadFile, kinds: Iterable[str], max_mb: int) -> str:
    kinds = list(kinds)
    kind = extension_of(upload.filename)
    if kind not in kinds or not is_genuine(upload, kind):
        names = ", ".join(f".{name}" for name in kinds)
        raise Invalid(f"Tệp không đúng định dạng {names}.")
    if size_of(upload) > max_mb * MB:
        raise Invalid(f"Tệp lớn hơn giới hạn {max_mb} MB của đợt.")
    return kind


def read(upload: UploadFile, kinds: Iterable[str], max_mb: int) -> tuple[bytes, str]:
    kind = check(upload, kinds, max_mb)
    return upload.file.read(), kind


def save(upload: UploadFile, kinds: Iterable[str], max_mb: int) -> str:
    return save_bytes(*read(upload, kinds, max_mb))


def check_signature(image: str | None) -> None:
    if not image or not is_signature(image):
        raise Invalid("Ảnh chữ ký không hợp lệ. Hãy ký lại.")


def save_signature(image: str) -> str:
    check_signature(image)
    return save_bytes(b64decode(image.removeprefix(SIGNATURE_PREFIX)), "png")


def save_bytes(data: bytes, extension: str) -> str:
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    key = f"{uuid4().hex}.{extension}"
    (settings.storage_dir / key).write_bytes(data)
    return key


def facts_path(key: str) -> Path:
    return (settings.storage_dir / Path(key).name).with_suffix(".json")


def keep_facts(key: str, facts: Mapping[str, object]) -> None:
    facts_path(key).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


def read_facts(key: str) -> dict[str, object] | None:
    path = facts_path(key)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def path_of(key: str) -> Path:
    path = settings.storage_dir / Path(key).name
    if not path.is_file():
        raise Missing("Không tìm thấy tệp.")
    return path


def send(key: str, name: str) -> FileResponse:
    return FileResponse(path_of(key), filename=f"{name}{Path(key).suffix}")

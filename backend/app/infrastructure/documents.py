from collections.abc import Mapping
from io import BytesIO
from pathlib import Path

from docx.image.image import Image
from docx.shared import Mm
from docxtpl import DocxTemplate, InlineImage

from app.infrastructure import storage

TEMPLATES = Path(__file__).parents[1] / "templates"
SIGNATURE_WIDTH = 35
SIGNATURE_HEIGHT = 16


def render(name: str, values: Mapping[str, object]) -> bytes:
    template = DocxTemplate(TEMPLATES / name)

    def picture(key: str) -> InlineImage:
        path = str(storage.path_of(key))
        image = Image.from_file(path)
        width = min(SIGNATURE_WIDTH, SIGNATURE_HEIGHT * image.px_width / image.px_height)
        return InlineImage(template, path, width=Mm(width))

    template.render({**values, "picture": picture}, autoescape=True)
    buffer = BytesIO()
    template.save(buffer)
    return buffer.getvalue()

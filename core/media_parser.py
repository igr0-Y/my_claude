import base64
import io
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from docx import Document
from pypdf import PdfReader


def compress_image_to_base64(raw_bytes: bytes, skip_small: bool = False) -> str | None:
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        if skip_small and (img.width < 80 or img.height < 80):
            return None

        if img.mode != "RGB":
            img = img.convert("RGB")

        img.thumbnail((1568, 1568))

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        return f"data:image/jpeg;base64,{b64}"
    except Exception:
        return None


def _extract_pptx_shape(shape, text_parts: list[str], images: list[str], skip_small: bool = True):
    if shape.has_text_frame:
        text = shape.text_frame.text.strip()
        if text:
            text_parts.append(text)

    if shape.has_table:
        for row in shape.table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            if row_text.strip(" |"):
                text_parts.append(row_text)

    if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
        b64 = compress_image_to_base64(shape.image.blob, skip_small=True)
        if b64:
            images.append(b64)

    if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
        for sub in shape.shapes:
            _extract_pptx_shape(sub, text_parts, images)


def parse_pptx(raw_bytes: bytes) -> tuple[str, list[str]]:
    prs = Presentation(io.BytesIO(raw_bytes))
    slides_text = []
    images = []

    for idx, slide in enumerate(prs.slides, 1):
        parts = []
        for shape in slide.shapes:
            _extract_pptx_shape(shape, parts, images)
        if parts:
            slides_text.append(f"--- Слайд {idx} ---\n" + "\n".join(parts))

    return "\n\n".join(slides_text), images


def parse_docx(raw_bytes: bytes) -> str:
    doc = Document(io.BytesIO(raw_bytes))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    return "\n".join(parts)


def parse_pdf(raw_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(raw_bytes))
    pages = []
    for idx, page in enumerate(reader.pages, 1):
        txt = (page.extract_text() or "").strip()
        if txt:
            pages.append(f"--- Стр. {idx} ---\n{txt}")
    return "\n\n".join(pages)
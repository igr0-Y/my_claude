import re
import os
import uuid
import openpyxl
from openpyxl.styles import Font
from docx import Document
from docx.shared import Pt, Cm, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


GENERATED_DIR = "generated_files"
os.makedirs(GENERATED_DIR, exist_ok=True)



TRANSLIT_DICT = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
    'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
    'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'shch',
    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya'
}


def transliterate(text: str) -> str:
    res = []
    for ch in text.lower():
        res.append(TRANSLIT_DICT.get(ch, ch))
    slug = "".join(res)
    slug = re.sub(r'[^a-z0-9_.-]+', '_', slug)
    return slug.strip('_')


def _make_safe_path(filename: str, ext: str, fallback_title: str = "") -> tuple[str, str]:
    raw = filename.strip() if filename else ""
    if not raw or raw.lower() in ("document", "report", "file", "document.docx", "file.docx"):
        raw = fallback_title or "report"

    clean = transliterate(os.path.basename(raw))
    if not clean.endswith(ext):
        clean += ext

    # Делаем читаемое имя: short_id + нормальное имя темы
    final_name = f"{uuid.uuid4().hex[:4]}_{clean}"
    return final_name, os.path.join(GENERATED_DIR, final_name)


def _apply_tnr_font(obj, size_pt: int = 14, bold: bool = False):
    font = obj.font
    font.name = "Times New Roman"
    font.size = Pt(size_pt)
    font.bold = bold
    font.color.rgb = RGBColor(0, 0, 0)
    rPr = obj._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), "Times New Roman")


def _setup_gost_margins(section):
    section.top_margin = Mm(20)
    section.bottom_margin = Mm(20)
    section.left_margin = Mm(30)
    section.right_margin = Mm(10)


def _add_page_number_footer(section, start_page: int | None = None):
    section.footer.is_linked_to_previous = False
    if start_page is not None:
        sectPr = section._sectPr
        pgNumType = sectPr.find(qn("w:pgNumType"))
        if pgNumType is None:
            pgNumType = OxmlElement("w:pgNumType")
            sectPr.append(pgNumType)
        pgNumType.set(qn("w:start"), str(start_page))

    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    run = p.add_run()
    _apply_tnr_font(run, size_pt=12, bold=False)

    for tag, attrs in (
        ("w:fldChar", {"w:fldCharType": "begin"}),
        ("w:instrText", {"xml:space": "preserve"}),
        ("w:fldChar", {"w:fldCharType": "separate"}),
        ("w:fldChar", {"w:fldCharType": "end"}),
    ):
        el = OxmlElement(tag)
        for k, v in attrs.items():
            el.set(qn(k), v)
        if tag == "w:instrText":
            el.text = "PAGE"
        run._r.append(el)


def _clear_footer(section):
    section.footer.is_linked_to_previous = False
    for p in section.footer.paragraphs:
        p.text = ""


def _insert_toc_field(doc: Document):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run()
    _apply_tnr_font(run, size_pt=14, bold=False)

    for tag, attrs in (
        ("w:fldChar", {"w:fldCharType": "begin"}),
        ("w:instrText", {"xml:space": "preserve"}),
        ("w:fldChar", {"w:fldCharType": "separate"}),
        ("w:fldChar", {"w:fldCharType": "end"}),
    ):
        el = OxmlElement(tag)
        for k, v in attrs.items():
            el.set(qn(k), v)
        if tag == "w:instrText":
            el.text = 'TOC \\o "1-2" \\h \\z \\u'
        run._r.append(el)

    # При открытии Word сам предложит обновить номера страниц в содержании
    update_fields = OxmlElement("w:updateFields")
    update_fields.set(qn("w:val"), "true")
    doc.settings.element.append(update_fields)


def _add_gost_body_text(doc: Document, text: str):
    for line in str(text).split("\n"):
        clean_line = line.strip()
        if not clean_line:
            continue
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(clean_line)
        _apply_tnr_font(run, size_pt=14, bold=False)


def _add_gost_table(doc: Document, table_data: dict | list, table_num: int):
    if isinstance(table_data, dict):
        t_title = str(table_data.get("title") or "").strip().rstrip(".")
        rows = table_data.get("rows") or []
    else:
        t_title = ""
        rows = table_data

    if not rows:
        return

    # Название таблицы над таблицей, по центру, без отступа, в одну строку
    caption = doc.add_paragraph()
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.first_line_indent = Cm(0)
    caption.paragraph_format.line_spacing = 1.5
    caption.paragraph_format.space_before = Pt(6)
    caption.paragraph_format.space_after = Pt(0)
    cap_text = f"Таблица {table_num} - {t_title}" if t_title else f"Таблица {table_num}"
    cap_run = caption.add_run(cap_text)
    _apply_tnr_font(cap_run, size_pt=14, bold=False)

    num_cols = max(len(r) for r in rows)
    if num_cols == 0:
        return

    table = doc.add_table(rows=len(rows), cols=num_cols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(str(val))
            # Строго 12 пт, интервал 1.0, ЖИРНЫМ НЕ ВЫДЕЛЯЕТСЯ НИЧЕГО
            _apply_tnr_font(run, size_pt=12, bold=False)


def create_word_doc(
    filename: str,
    title: str = "",
    chapters: list[dict] | None = None,
    appendices: list[dict] | None = None,
    include_toc: bool = True,
    start_page: int = 3,
    sections: list[dict] | None = None,
) -> str:
    doc = Document()
    items = chapters if chapters is not None else (sections or [])

    # Настраиваем базовые стили (Normal, Heading 1, Heading 2) под ГОСТ
    normal = doc.styles["Normal"]
    _apply_tnr_font(normal, size_pt=14, bold=False)

    h1_style = doc.styles["Heading 1"]
    _apply_tnr_font(h1_style, size_pt=14, bold=True)
    h1_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1_style.paragraph_format.first_line_indent = Cm(0)
    h1_style.paragraph_format.line_spacing = 1.5
    h1_style.paragraph_format.space_before = Pt(0)
    h1_style.paragraph_format.space_after = Pt(0)

    h2_style = doc.styles["Heading 2"]
    _apply_tnr_font(h2_style, size_pt=14, bold=True)
    h2_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    h2_style.paragraph_format.first_line_indent = Cm(1.25)
    h2_style.paragraph_format.line_spacing = 1.5
    h2_style.paragraph_format.space_before = Pt(0)
    h2_style.paragraph_format.space_after = Pt(0)

    # Секция 1: Содержание (на листе содержания номер страницы НЕ проставляется)
    sec1 = doc.sections[0]
    _setup_gost_margins(sec1)
    if include_toc:
        _clear_footer(sec1)
        toc_h = doc.add_paragraph()
        toc_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        toc_h.paragraph_format.first_line_indent = Cm(0)
        toc_h.paragraph_format.line_spacing = 1.5
        toc_h.paragraph_format.space_after = Pt(0)
        r = toc_h.add_run("СОДЕРЖАНИЕ")
        _apply_tnr_font(r, size_pt=14, bold=True)
        _insert_toc_field(doc)

        # Секция 2: Основной текст (нумерация по центру внизу, по умолчанию с 3-й стр.)
        body_sec = doc.add_section(WD_SECTION.NEW_PAGE)
        _setup_gost_margins(body_sec)
        _add_page_number_footer(body_sec, start_page=start_page)
    else:
        _add_page_number_footer(sec1, start_page=start_page)

    table_counter = 0

    for idx, ch in enumerate(items):
        if idx > 0:
            doc.add_page_break()  # Каждая структурная часть начинается с новой страницы

        ch_heading = str(ch.get("heading") or "").strip().rstrip(".")
        if ch_heading:
            p = doc.add_paragraph(style="Heading 1")
            r = p.add_run(ch_heading)
            _apply_tnr_font(r, size_pt=14, bold=True)

        if ch.get("text"):
            _add_gost_body_text(doc, ch["text"])

        if ch.get("table"):
            table_counter += 1
            _add_gost_table(doc, ch["table"], table_counter)

        # Параграфы внутри главы следуют друг за другом БЕЗ разрыва страницы и пробелов
        for sub in ch.get("subsections") or []:
            sub_heading = str(sub.get("heading") or "").strip().rstrip(".")
            if sub_heading:
                p_sub = doc.add_paragraph(style="Heading 2")
                r_sub = p_sub.add_run(sub_heading)
                _apply_tnr_font(r_sub, size_pt=14, bold=True)

            if sub.get("text"):
                _add_gost_body_text(doc, sub["text"])

            if sub.get("table"):
                table_counter += 1
                _add_gost_table(doc, sub["table"], table_counter)

    # Секция 3: Приложения (нумерация страниц НЕ ставится)
    if appendices:
        app_sec = doc.add_section(WD_SECTION.NEW_PAGE)
        _setup_gost_margins(app_sec)
        _clear_footer(app_sec)

        for idx, app in enumerate(appendices, 1):
            if idx > 1:
                doc.add_page_break()

            # Правый край: Приложение N (жирным не выделяется ничего)
            p_right = doc.add_paragraph()
            p_right.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p_right.paragraph_format.first_line_indent = Cm(0)
            p_right.paragraph_format.line_spacing = 1.5
            p_right.paragraph_format.space_after = Pt(0)
            r_right = p_right.add_run(f"Приложение {idx}")
            _apply_tnr_font(r_right, size_pt=14, bold=False)

            app_title = str(app.get("title") or "").strip().rstrip(".")
            if app_title:
                p_title = doc.add_paragraph()
                p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_title.paragraph_format.first_line_indent = Cm(0)
                p_title.paragraph_format.line_spacing = 1.5
                p_title.paragraph_format.space_after = Pt(0)
                r_title = p_title.add_run(app_title)
                _apply_tnr_font(r_title, size_pt=14, bold=False)

            if app.get("text"):
                _add_gost_body_text(doc, app["text"])

            if app.get("table"):
                table_counter += 1
                _add_gost_table(doc, app["table"], table_counter)

    final_name, path = _make_safe_path(filename, ".docx")
    doc.save(path)
    return final_name


def create_excel_doc(filename: str, sheets: list[dict]) -> str:
    wb = openpyxl.Workbook()
    default_sheet = wb.active

    if not sheets:
        sheets = [{"name": "Лист1", "rows": []}]

    for idx, sheet_data in enumerate(sheets):
        sheet_name = str(sheet_data.get("name") or f"Лист{idx + 1}")[:31]
        ws = default_sheet if idx == 0 else wb.create_sheet(title=sheet_name)
        if idx == 0:
            ws.title = sheet_name

        rows = sheet_data.get("rows", [])
        for r_idx, row in enumerate(rows):
            ws.append(row)
            if r_idx == 0:
                for cell in ws[1]:
                    cell.font = Font(bold=True)

        for col in ws.columns:
            max_len = max((len(str(cell.value or "")) for cell in col), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 50)

    final_name, path = _make_safe_path(filename, ".xlsx")
    wb.save(path)
    return final_name
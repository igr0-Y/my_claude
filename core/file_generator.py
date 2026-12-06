import os
import uuid
from docx import Document
import openpyxl
from openpyxl.styles import Font

GENERATED_DIR = "generated_files"
os.makedirs(GENERATED_DIR, exist_ok=True)


def _make_safe_path(filename, ext):
    clean_name = os.path.basename(filename).strip() or f"document{ext}"
    if not clean_name.lower().endswith(ext):
        clean_name += ext
    final_name = f"{uuid.uuid4().hex[:8]}_{clean_name}"
    return final_name, os.path.join(GENERATED_DIR, final_name)


def create_word_doc(filename, title, sections):
    doc = Document()
    if title:
        doc.add_heading(title, level=0)

    for sec in sections:
        heading = sec.get("heading")
        if heading:
            doc.add_heading(heading, level=1)

        text = sec.get("text")
        if text:
            for line in str(text).split("\n"):
                if line.strip():
                    doc.add_paragraph(line)

        table_rows = sec.get("table")
        if table_rows:
            num_cols = max(len(r) for r in table_rows)
            if num_cols > 0:
                table = doc.add_table(rows=len(table_rows), cols=num_cols)
                table.style = "Table Grid"
                for r_idx, row in enumerate(table_rows):
                    for c_idx, val in enumerate(row):
                        table.cell(r_idx, c_idx).text = str(val)

    final_name, path = _make_safe_path(filename, ".docx")
    doc.save(path)
    return final_name


def create_excel_doc(filename, sheets):
    wb = openpyxl.Workbook()
    default_sheet = wb.active

    if not sheets:
        sheets = [{"name": "Лист1", "rows": []}]

    for idx, sheet_data in enumerate(sheets):
        sheet_name = str(sheet_data.get("name") or f"Лист{idx + 1}")[:31]  # лимит Excel — 31 символ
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
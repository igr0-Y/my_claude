import os
from core.tools_schemas import TOOLS
from database.crud import attachment_by_filename, upsert_memory, create_attachment
from core.file_generator import create_word_doc, create_excel_doc
from core.media_parser import parse_docx


def execute_tool(tool_name, args, db, chat_id, user_id):
    if tool_name == "read_file":
        filename = args.get("filename", "")
        file = attachment_by_filename(db, chat_id, filename)

        if file:
            return f"Содержимое {file.filename}:\n{file.extracted_text}"

        target = os.path.basename(filename).strip().lower()
        gen_dir = "generated_files"
        if os.path.exists(gen_dir):
            for fname in os.listdir(gen_dir):
                if fname.lower() == target or fname.lower().endswith(target):
                    full_p = os.path.join(gen_dir, fname)
                    if fname.endswith(".docx"):
                        with open(full_p, "rb") as f:
                            return f"Содержимое сгенерированного документа {fname}:\n{parse_docx(f.read())}"
                    elif fname.endswith(".xlsx"):
                        return f"Файл {fname} доступен в папке generated_files (Excel-таблица)."

        return "Ошибка: файл с таким именем не найден в этом чате"

    elif tool_name == "create_word":
        filename = args.get("filename", "report.docx")
        title = args.get("title", "")
        chapters = args.get("chapters")
        appendices = args.get("appendices")
        include_toc = args.get("include_toc", True)
        start_page = args.get("start_page", 3)

        saved_name = create_word_doc(
            filename=filename,
            title=title,
            chapters=chapters,
            appendices=appendices,
            include_toc=include_toc,
            start_page=start_page
        )

        text_copy = [f"# {title}"] if title else []
        for ch in (chapters or []):
            if ch.get("heading"): text_copy.append(f"## {ch['heading']}")
            if ch.get("text"): text_copy.append(ch["text"])
            for sub in ch.get("subsections") or []:
                if sub.get("heading"): text_copy.append(f"### {sub['heading']}")
                if sub.get("text"): text_copy.append(sub["text"])

        extracted_text = "\n\n".join(text_copy)

        try:
            create_attachment(
                db=db,
                chat_id=chat_id,
                message_id=None,
                filename=saved_name,
                kind="docx",
                extracted_text=extracted_text
            )
        except Exception as e:
            print(f"Не удалось зарегистрировать вложение: {e}")

        return f"Файл успешно создан! Обязательно вставь эту ссылку в свой ответ: [📥 Скачать {saved_name}](/files/{saved_name})"

    elif tool_name == "create_excel":
        filename = args.get("filename", "table.xlsx")
        sheets = args.get("sheets")

        saved_name = create_excel_doc(filename, sheets)

        try:
            create_attachment(
                db=db,
                chat_id=chat_id,
                message_id=None,
                filename=saved_name,
                kind="xlsx",
                extracted_text=f"Сгенерированная таблица Excel: {saved_name}"
            )
        except Exception:
            pass

        return f"Файл успешно создан! Обязательно вставь эту ссылку в свой ответ: [📥 Скачать {saved_name}](/files/{saved_name})"

    elif tool_name == "save_memory":
        path = args.get("path")
        content = args.get("content")

        if path and content:
            upsert_memory(db, user_id, path, content)
            return f"Память сохранена в {path}"
        return "Ошибка: нет пути или контента"

    else:
        return f"{tool_name}? Такого инструмента нет!"


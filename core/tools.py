from core.tools_schemas import TOOLS
from core.file_generator import create_word_doc, create_excel_doc
from database.crud import attachment_by_filename, upsert_memory


def execute_tool(tool_name, args, db, chat_id, user_id):
    if tool_name == "read_file":
        filename = args.get("filename", "")
        file = attachment_by_filename(db, chat_id, filename)

        if file:
            return f"Содержимое {file.filename}:\n{file.extracted_text}"
        return "Ошибка: файл с таким именем не найден в этом чате"

    elif tool_name == "save_memory":
        path = args.get("path")
        content = args.get("content")

        if path and content:
            upsert_memory(db, user_id, path, content)
        else:
            return "Ошибка: нет пути или контента"
        return f"Память сохранена в {path}"

    elif tool_name == "create_word":
        filename = args.get("filename")
        title = args.get("title")
        sections = args.get("sections")

        saved_name = create_word_doc(filename, title, sections)

        return f"Файл создан! Обязательно вставь эту ссылку в свой ответ пользователю: [📥 Скачать {saved_name}](/files/{saved_name})"

    elif tool_name == "create_excel":
        filename = args.get("filename")
        sheets = args.get("sheets")

        saved_name = create_excel_doc(filename, sheets)

        return f"Файл создан! Обязательно вставь эту ссылку в свой ответ пользователю: [📥 Скачать {saved_name}](/files/{saved_name})"

    else:
        return f"{tool_name}? Такого инструмента нет!"


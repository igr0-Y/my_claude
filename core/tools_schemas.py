TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": (
                "Читает полный текст прикреплённого к этому чату файла. "
                "Используй, когда нужно посмотреть код или содержимое файла из списка доступных файлов."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": "Имя или полный путь файла из списка доступных файлов чата"
                    }
                },
                "required": ["filename"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_memory",
            "description": (
                "Сохраняет или обновляет важный долгосрочный факт о пользователе, его проектах, "
                "стеке, целях или предпочтениях, чтобы помнить это в будущих чатах."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Короткий логичный путь/имя заметки, например: 'user/profile.md' или 'projects/my_claude.md'"
                    },
                    "content": {
                        "type": "string",
                        "description": "Краткое, ёмкое содержимое факта"
                    }
                },
                "required": ["path", "content"]
            }
        }
    },
{
        "type": "function",
        "function": {
            "name": "create_word",
            "description": (
                "Создаёт настоящий Word-документ (.docx) на сервере и возвращает ссылку для скачивания. "
                "Вызывай, когда пользователь просит сделать документ, отчёт, конспект или файл в Word."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {"type": "string", "description": "Имя файла на латинице, например report.docx"},
                    "title": {"type": "string", "description": "Главный заголовок документа"},
                    "sections": {
                        "type": "array",
                        "description": "Список разделов документа",
                        "items": {
                            "type": "object",
                            "properties": {
                                "heading": {"type": "string", "description": "Подзаголовок раздела (необязательно)"},
                                "text": {"type": "string", "description": "Текст раздела (необязательно)"},
                                "table": {
                                    "type": "array",
                                    "description": "Таблица: список строк, первая строка — заголовки столбцов (необязательно)",
                                    "items": {"type": "array", "items": {"type": "string"}}
                                }
                            }
                        }
                    }
                },
                "required": ["filename", "title", "sections"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_excel",
            "description": (
                "Создаёт настоящий Excel-файл (.xlsx) с таблицами и формулами (=SUM, =B2*C2 и т.д.) "
                "и возвращает ссылку для скачивания."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {"type": "string", "description": "Имя файла на латинице, например table.xlsx"},
                    "sheets": {
                        "type": "array",
                        "description": "Список листов Excel",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string", "description": "Название листа"},
                                "rows": {
                                    "type": "array",
                                    "description": "Строки таблицы (поддерживаются числа, текст и формулы, начинающиеся с '=')",
                                    "items": {"type": "array"}
                                }
                            },
                            "required": ["name", "rows"]
                        }
                    }
                },
                "required": ["filename", "sheets"]
            }
        }
    }
]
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
                "Создаёт Word-документ (.docx) строго по ГОСТ 2.105-95 (Times New Roman 14pt, 1.5 интервал, "
                "абзац 1.25см, поля 30/10/20/20мм, автосодержание, нумерация с 3 стр., таблицы 12pt без жирного, приложения без нумерации)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": "Осмысленное, понятное имя файла латиницей по теме документа. Например: otchet_pm02_exchange_teams.docx, dnevnik_uchebnoy_praktiki.docx"
                    },
                    "include_toc": {"type": "boolean", "description": "Вставить ли лист СОДЕРЖАНИЕ (по умолчанию true)"},
                    "start_page": {"type": "integer", "description": "С какой страницы начинать нумерацию после содержания (по умолчанию 3 для отчётов после титульника и задания)"},
                    "chapters": {
                        "type": "array",
                        "description": "Крупные структурные части (ВВЕДЕНИЕ, ГЛАВА 1, ГЛАВА 2, ЗАКЛЮЧЕНИЕ, СПИСОК ИСТОЧНИКОВ). Каждая начинается с новой страницы.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "heading": {"type": "string", "description": "Название части/главы БЕЗ точки в конце"},
                                "text": {"type": "string", "description": "Текст части"},
                                "table": {
                                    "type": "object",
                                    "properties": {
                                        "title": {"type": "string", "description": "Название таблицы"},
                                        "rows": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}}
                                    }
                                },
                                "subsections": {
                                    "type": "array",
                                    "description": "Параграфы внутри главы (идут друг за другом без разрыва страницы)",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "heading": {"type": "string", "description": "Название параграфа (например '1.1 Общие сведения')"},
                                            "text": {"type": "string", "description": "Текст параграфа"},
                                            "table": {
                                                "type": "object",
                                                "properties": {
                                                    "title": {"type": "string"},
                                                    "rows": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}}
                                                }
                                            }
                                        }
                                    }
                                }
                            },
                            "required": ["heading"]
                        }
                    },
                    "appendices": {
                        "type": "array",
                        "description": "Приложения (минимум 3 для отчёта). Выводятся в конце без нумерации страниц.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string", "description": "Название приложения"},
                                "text": {"type": "string", "description": "Текст или листинг кода приложения"},
                                "table": {
                                    "type": "object",
                                    "properties": {
                                        "title": {"type": "string"},
                                        "rows": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}}
                                    }
                                }
                            },
                            "required": ["title"]
                        }
                    }
                },
                "required": ["filename", "chapters"]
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
                    "filename": {
                        "type": "string",
                        "description": "Осмысленное, понятное имя файла латиницей по теме документа. Например: otchet_pm02_exchange_teams.docx, dnevnik_uchebnoy_praktiki.docx"
                    },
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
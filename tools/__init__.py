from .file_tools import *
from .dnd_tools import *

TOOLS = {
    "read_file": read_file,
    "write_file": write_file,
    "list_files": list_files,
    "search_in_files": search_in_files,
    "roll_dice": roll_dice,
    "create_character": create_character,
    "load_character": load_character,
}

TOOLS_DESCRIPTION = """
Доступные магические заклинания:
- roll_dice(sides, count) - бросить кубики
- create_character(name, race, class) - создать персонажа
- read_file(file_path) - прочитать файл
- write_file(file_path, content) - записать файл
- list_files(directory) - список файлов
- search_in_files(query, directory) - найти в файлах
"""
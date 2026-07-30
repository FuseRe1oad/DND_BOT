import json
import secrets
import random
from security import safe_path
from logger import setup_logger

logger = setup_logger(__name__)

RACES = ["Человек", "Эльф", "Дварф", "Полурослик", "Тифлинг", "Драконорожденный", "Полуорк", "Гном"]
CLASSES = ["Воин", "Маг", "Разбойник", "Жрец", "Следопыт", "Паладин", "Бард", "Друид", "Монах"]

def true_random_dice(sides: int, count: int) -> list:
    """Настоящий рандом через secrets"""
    results = []
    for _ in range(count):
        roll = secrets.randbelow(sides) + 1
        results.append(roll)
    return results

def roll_dice(sides: int = 20, count: int = 1) -> str:
    """Бросает кубики с использованием настоящего рандома"""
    # Используем secrets для настоящей случайности
    results = true_random_dice(sides, count)
    total = sum(results)
    logger.info(f"Бросок {count}d{sides}: {results} = {total}")
    
    dice_name = f"d{sides}"
    if count > 1:
        dice_name = f"{count}{dice_name}"
    
    result_str = ", ".join(map(str, results))
    return f"🎲 **{dice_name}** → {result_str} = **{total}**"

def create_character(name: str, race: str = None, char_class: str = None) -> str:
    """Создаёт нового персонажа D&D с использованием настоящего рандома"""
    if not race:
        race = secrets.choice(RACES)  # Настоящий рандом
    if not char_class:
        char_class = secrets.choice(CLASSES)  # Настоящий рандом

    stats = {}
    for stat in ["Сила", "Ловкость", "Выносливость", "Интеллект", "Мудрость", "Харизма"]:
        # Бросаем 4d6, отбрасываем минимальный (настоящий рандом)
        rolls = sorted([secrets.randbelow(6) + 1 for _ in range(4)], reverse=True)
        stats[stat] = sum(rolls[:3])

    # Модификаторы
    mods = {}
    for stat, value in stats.items():
        mod = (value - 10) // 2
        mods[stat] = f"{'+' if mod >= 0 else ''}{mod}"

    character = {
        "name": name,
        "race": race,
        "class": char_class,
        "level": 1,
        "stats": stats,
        "mods": mods,
        "hp": secrets.randbelow(5) + 8 + ((stats["Выносливость"] - 10) // 2),
        "ac": 10 + ((stats["Ловкость"] - 10) // 2),
    }

    # Сохраняем персонажа
    filename = f"workspace/characters/{name.lower().replace(' ', '_')}.json"
    path = safe_path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(character, indent=2, ensure_ascii=False), encoding='utf-8')
    logger.info(f"Создан персонаж: {name}")

    # Красивый вывод
    text = f"""🧙‍♂️ **Новый герой создан!**

**Имя:** {name}
**Раса:** {race}
**Класс:** {char_class} (уровень 1)

**Характеристики:**
"""
    for stat, value in stats.items():
        text += f"  • {stat}: {value} (мод. {mods[stat]})\n"
    
    text += f"""
**Жизни (HP):** {character['hp']}
**Класс брони (AC):** {character['ac']}

📁 Сохранён в `characters/{name.lower().replace(' ', '_')}.json`
"""
    return text

def load_character(name: str) -> str:
    """Загружает сохранённого персонажа"""
    try:
        path = safe_path(f"workspace/characters/{name.lower().replace(' ', '_')}.json")
        if not path.exists():
            return f"❌ Персонаж '{name}' не найден."
        data = json.loads(path.read_text(encoding='utf-8'))
        
        text = f"📜 **{data['name']}** ({data['race']}, {data['class']} ур.{data['level']})\n\n"
        text += "**Характеристики:**\n"
        for stat, value in data['stats'].items():
            mod = data['mods'].get(stat, '0')
            text += f"  • {stat}: {value} (мод. {mod})\n"
        
        text += f"\n**HP:** {data['hp']} | **AC:** {data['ac']}"
        return text
    except Exception as e:
        logger.error(f"Ошибка загрузки персонажа {name}: {e}")
        return f"❌ Ошибка загрузки: {e}"
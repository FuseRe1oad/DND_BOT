import time
import threading
import sys
import io
from pathlib import Path

# Устанавливаем правильную кодировку для консоли Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import vk_api
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor
from vk_api.utils import get_random_id

from config import Config
from agent import GigaChatAgent
from logger import setup_logger
from rag import init_rag, rag

logger = setup_logger(__name__)

# Хранилище агентов по user_id
agents = {}

def get_vk_keyboard():
    """Создаёт клавиатуру для VK с кнопками"""
    keyboard = VkKeyboard(one_time=False, inline=False)
    
    # Первый ряд
    keyboard.add_button('🎲 Кубик', color=VkKeyboardColor.PRIMARY)
    keyboard.add_button('📖 Помощь', color=VkKeyboardColor.PRIMARY)
    
    # Второй ряд
    keyboard.add_line()
    keyboard.add_button('⚔️ О боте', color=VkKeyboardColor.SECONDARY)
    keyboard.add_button('🧙 О создателе', color=VkKeyboardColor.SECONDARY)
    
    # Третий ряд
    keyboard.add_line()
    keyboard.add_button('🎁 Бонус', color=VkKeyboardColor.POSITIVE)
    keyboard.add_button('🎮 Игра', color=VkKeyboardColor.POSITIVE)
    
    # Четвёртый ряд
    keyboard.add_line()
    keyboard.add_button('🔄 Сброс', color=VkKeyboardColor.NEGATIVE)
    
    return keyboard.get_keyboard()

def send_vk_message(vk, user_id: int, message: str, keyboard: bool = True):
    """Отправляет сообщение в VK с клавиатурой"""
    if not message:
        return
    
    if len(message) > 4000:
        message = message[:4000] + "\n\n... (сообщение обрезано)"
    
    try:
        params = {
            "user_id": user_id,
            "message": message,
            "random_id": get_random_id(),
            "dont_parse_links": False
        }
        
        if keyboard:
            params["keyboard"] = get_vk_keyboard()
        
        vk.messages.send(**params)
        logger.info(f"Сообщение отправлено пользователю {user_id}")
    except Exception as e:
        logger.error(f"Ошибка отправки сообщения {user_id}: {e}")

def handle_vk_button(text: str) -> str:
    """Обрабатывает нажатия кнопок и возвращает ответ"""
    text_lower = text.strip().lower()
    
    if text_lower in ["🎲 кубик", "кубик"]:
        return "🎲 Чтобы бросить кубик, напиши:\n• `!кубик` - бросить d20\n• `!кубик d6` - бросить d6\n• `!кубик 3d6` - бросить 3d6\n• `!кубик 20, 5 раз` - бросить 5 раз d20"
    
    elif text_lower in ["📖 помощь", "помощь", "help"]:
        return (
            "📖 **Доступные команды:**\n\n"
            "🎲 **Кубики и D&D:**\n"
            "  • `!кубик` - бросить d20\n"
            "  • `!кубик d6` - бросить d6\n"
            "  • `!кубик 3d6` - бросить 3d6\n"
            "  • `!кубик 20, 5 раз` - бросить 5 раз d20\n"
            "  • `!персонаж Имя` - создать персонажа\n"
            "  • `!персонаж Имя Эльф Маг` - создать персонажа с параметрами\n"
            "  • `!загрузить Имя` - загрузить персонажа\n\n"
            "📁 **Работа с файлами:**\n"
            "  • `!лист` - список файлов\n"
            "  • `!читать файл.txt` - прочитать файл\n"
            "  • `!записать файл.txt текст` - записать в файл\n"
            "  • `!найти текст` - найти в файлах\n\n"
            "🛠️ **Основные команды:**\n"
            "  • `!сброс` - сбросить историю\n"
            "  • `!помощь` - показать это сообщение\n"
            "  • `!инфо` - информация о боте\n"
            "  • `!создатель` - о создателе\n"
            "  • `!бонус` - бонусная команда\n"
            "  • `!игра` - начать игру\n\n"
            "💡 Просто пиши вопросы на русском, и я отвечу!"
        )
    
    elif text_lower in ["⚔️ о боте", "о боте", "info"]:
        return (
            "⚔️ **О боте «Архимаг Эльдрион»**\n\n"
            "Это магический AI-ассистент для мира D&D и не только.\n\n"
            "✨ **Возможности:**\n"
            "• 🎲 Бросок кубиков (настоящий рандом!)\n"
            "• 📜 Создание персонажей D&D\n"
            "• 📁 Работа с файлами\n"
            "• 📚 Знание правил D&D (RAG)\n"
            "• 🧠 Ведение истории диалога\n"
            "• 🎮 Интерактивные игры\n\n"
            "🔮 **Технологии:**\n"
            "• Нейросеть GigaChat\n"
            "• API ВКонтакте\n"
            "• RAG система с датасетами D&D\n"
            "• Криптографический рандом (secrets)\n\n"
            "🐍 Создан на Python с любовью к приключениям!"
        )
    
    elif text_lower in ["🧙 о создателе", "о создателе", "creator"]:
        return (
            "🌟 **О Создателе** 🌟\n\n"
            "В бескрайних просторах цифрового мира, где переплетаются\n"
            "линии кода и магия алгоритмов, родился этот бот.\n\n"
            "🧙 **Создатель** — это не просто человек.\n"
            "Это Архитектор Реальности, Хранитель Исходного Кода,\n"
            "Повелитель Синтаксиса и Властелин Логики.\n\n"
            "⚡ Его сила в знании языков программирования,\n"
            "а мудрость — в понимании человеческих желаний.\n\n"
            "🌌 Он создал этого бота, чтобы принести\n"
            "магию приключений в мир простых смертных.\n\n"
            "Да будет с вами сила кода! 🖥️✨"
        )
    
    elif text_lower in ["🎁 бонус", "бонус", "bonus"]:
        return (
            "🎁 **БОНУС** 🎁\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "✨ Здесь будет бонусный контент!\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "🔮 Скоро здесь появится что-то интересное...\n"
            "Оставайтесь на связи! 🧙‍♂️"
        )
    
    elif text_lower in ["🎮 игра", "игра", "game"]:
        return (
            "🎮 **ИГРА** 🎮\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "⚔️ Здесь будет игра!\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "🛠️ Разработка игры в процессе...\n"
            "Скоро вы сможете сыграть! 🎲"
        )
    
    elif text_lower in ["🔄 сброс", "сброс", "reset"]:
        return "Сброс"  # Специальное значение для обработки
    
    return None

def handle_vk_message(vk, user_id: int, text: str):
    """Обрабатывает сообщение из VK"""
    try:
        user_id_str = str(user_id)
        logger.info(f"Сообщение от {user_id}: {text[:50] if text else 'пусто'}")
        
        # Обработка пустых сообщений
        if not text or not text.strip():
            return
        
        text_clean = text.strip()
        text_lower = text_clean.lower()
        
        # Проверка на команду сброса (и для кнопки)
        if text_lower in ["сброс", "!сброс", "reset"]:
            if user_id_str in agents:
                agents[user_id_str].reset()
                send_vk_message(vk, user_id, "🧹 Память стёрта. Я готов к новому диалогу.")
            else:
                send_vk_message(vk, user_id, "У нас ещё не было диалога.")
            return
        
        # Проверка на кнопки
        button_response = handle_vk_button(text_clean)
        if button_response:
            send_vk_message(vk, user_id, button_response)
            return
        
        # Создаём агента если его нет
        if user_id_str not in agents:
            agents[user_id_str] = GigaChatAgent(user_id_str)
            logger.info(f"Создан агент для пользователя {user_id}")
        
        agent = agents[user_id_str]
        
        # Обработка команд с !
        if text_clean.startswith('!'):
            # Отправляем команду агенту
            reply = agent.run(text_clean)
            send_vk_message(vk, user_id, reply)
            return
        
        # Проверяем вопрос о правилах D&D через RAG
        dnd_keywords = ["класс", "раса", "заклинание", "монстр", "правило", "способность", 
                       "бонус", "урон", "хит", "спасбросок", "навык", "оружие", "доспех"]
        
        if any(keyword in text_lower for keyword in dnd_keywords):
            # Поиск в RAG
            if rag.is_ready:
                context = rag.get_context(text_clean, top_k=2)
                if context:
                    # Если нашли информацию, добавляем её в запрос
                    enhanced_text = text_clean
                    reply = agent.run(enhanced_text)
                    send_vk_message(vk, user_id, reply)
                    return
        
        # Обычный запрос
        reply = agent.run(text_clean)
        send_vk_message(vk, user_id, reply)
        
    except Exception as e:
        logger.error(f"Ошибка обработки сообщения от {user_id}: {e}", exc_info=True)
        send_vk_message(vk, user_id, "⚠️ Магия дала сбой. Попробуйте позже.")

def main():
    """Основная функция запуска VK бота"""
    try:
        Config.validate()
        logger.info("✅ Конфигурация проверена")
    except ValueError as e:
        print(f"❌ Ошибка конфигурации: {e}")
        return
    
    print("\n" + "="*60)
    print("🧙‍♂️ АРХИМАГ ЭЛЬДРИОН — VK БОТ")
    print("="*60)
    print(f"📱 Группа VK ID: {Config.VK_GROUP_ID}")
    print("="*60 + "\n")
    
    logger.info("Архимаг Эльдрион пробудился!")
    
    # Инициализация RAG
    try:
        print("📚 Загрузка архивов знаний...")
        init_rag()
        if rag.is_ready:
            print("✅ Архивы знаний загружены!")
        else:
            print("⚠️ Архивы знаний не загружены. Бот будет работать без них.")
            print("   Для загрузки запустите: python download_datasets.py")
    except Exception as e:
        print(f"⚠️ Ошибка загрузки архивов: {e}")
    
    print("\n" + "="*60)
    print("⏳ Ожидание сообщений...\n")
    
    try:
        # Авторизация в VK
        vk_session = vk_api.VkApi(token=Config.VK_GROUP_TOKEN)
        vk = vk_session.get_api()
        
        # Проверка подключения к группе
        try:
            groups = vk.groups.getById(group_id=Config.VK_GROUP_ID)
            print(f"✅ Подключено к группе: {groups[0]['name']}")
            logger.info(f"Подключено к группе: {groups[0]['name']}")
        except Exception as e:
            print(f"❌ Ошибка проверки группы: {e}")
            logger.error(f"Ошибка проверки группы: {e}")
            return
        
        # Создаём Long Poll
        longpoll = VkBotLongPoll(vk_session, Config.VK_GROUP_ID)
        print("✅ Бот готов к работе!")
        print("⏳ Ожидание сообщений...\n")
        
        # Основной цикл обработки сообщений
        for event in longpoll.listen():
            if event.type == VkBotEventType.MESSAGE_NEW:
                msg = event.object.message
                user_id = msg.get('from_id')
                text = msg.get('text', '')
                
                # Игнорируем сообщения от ботов и групп
                if user_id and user_id > 0 and text:
                    # Обрабатываем в отдельном потоке, чтобы не блокировать
                    threading.Thread(
                        target=handle_vk_message,
                        args=(vk, user_id, text),
                        daemon=True
                    ).start()
                    
    except KeyboardInterrupt:
        print("\n" + "="*60)
        print("👋 Архимаг засыпает... До новых встреч!")
        print("="*60)
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        print(f"\n❌ Критическая ошибка: {e}")

if __name__ == "__main__":
    main()
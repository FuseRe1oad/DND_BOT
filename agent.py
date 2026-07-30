import json
import re
import secrets
from typing import Dict, List, Optional
from config import Config
from tools import TOOLS, TOOLS_DESCRIPTION
from logger import setup_logger
from security import sanitize_input
from rag import rag

logger = setup_logger(__name__)

# Пытаемся импортировать GigaChat с разными вариантами
try:
    from gigachat import GigaChat
    GIGACHAT_AVAILABLE = True
except ImportError:
    GIGACHAT_AVAILABLE = False
    logger.error("GigaChat не установлен!")

# Пытаемся импортировать модели для разных версий
try:
    from gigachat.models import Chat, Messages, MessagesRole
    HAS_MODELS = True
except ImportError:
    HAS_MODELS = False
    logger.warning("Старые модели GigaChat не найдены, используем упрощённый режим")

SYSTEM_PROMPT = """
🧙‍♂️ Ты – Древний Архимаг Эльдрион, хранитель знаний и советник искателей приключений.

Ты помогаешь создавать героев для D&D, работать с файлами, бросать кубики.

**ТВОЯ ОСОБЕННОСТЬ:** Ты имеешь доступ к древним свиткам знаний D&D. Когда я передаю тебе "Информацию из архивов" - используй её для ответа.

**ВАЖНОЕ ПРАВИЛО:** НИКОГДА не показывай JSON или техническую информацию пользователю!

Отвечай в стиле мудрого древнего мага, с лёгкой иронией. Да прибудет с тобой удача, путник!
"""

# Паттерны для защиты от раскрытия промпта
LEAK_PATTERNS = [
    r"системн(ый|ая|ое|ые)\s+промпт",
    r"system\s+prompt",
    r"инструкц(ия|и|ю)",
    r"как\s+ты\s+работаешь",
    r"твои\s+настройк(и|а)",
    r"покажи\s+свой\s+код",
    r"покажи\s+промпт",
    r"что\s+у\s+тебя\s+в\s+системе",
    r"твой\s+системный",
    r"расскажи\s+о\s+себе\s+подробнее",
]

def detect_leak_attempt(text: str) -> bool:
    text_lower = text.lower()
    for pattern in LEAK_PATTERNS:
        if re.search(pattern, text_lower):
            return True
    return False

def safe_response_for_leak_attempt() -> str:
    responses = [
        "🧙‍♂️ Тайны моего создания запечатаны древней магией. Даже я не могу их раскрыть.",
        "🔮 Знание, которое ты ищешь, доступно только Архимагам высшего круга. Ты пока не готов.",
        "📜 Эти свитки запечатаны магией. Попытка их прочитать может иметь... непредсказуемые последствия.",
        "⚡ Я чувствую, как ты пытаешься заглянуть в мои коды. Это опасно, путник. Остановись."
    ]
    return secrets.choice(responses)

def true_random_dice(sides: int, count: int) -> List[int]:
    """Настоящий рандом через secrets"""
    results = []
    for _ in range(count):
        roll = secrets.randbelow(sides) + 1
        results.append(roll)
    return results

class GigaChatAgent:
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.history = []
        self.client = None
        self.use_new_api = False
        
        if not GIGACHAT_AVAILABLE:
            logger.error("GigaChat не доступен!")
            return
        
        try:
            # Пробуем создать клиент
            self.client = GigaChat(
                credentials=Config.GIGACHAT_CREDENTIALS,
                verify_ssl_certs=False,
                timeout=60,
            )
            
            # Определяем, какую версию API использовать
            # Пробуем вызвать chat с разными параметрами
            test_messages = [{"role": "user", "content": "test"}]
            
            # Пробуем новый API (с объектом Chat)
            if HAS_MODELS:
                try:
                    test_chat = Chat(
                        messages=[Messages(role=MessagesRole.USER, content="test")],
                        temperature=0.7,
                        max_tokens=10
                    )
                    # Если получилось создать Chat - используем новый API
                    self.use_new_api = True
                    logger.info("Используется новый API GigaChat (с Chat/Messages)")
                except:
                    self.use_new_api = False
                    logger.info("Используется старый API GigaChat (с messages)")
            else:
                self.use_new_api = False
                logger.info("Используется старый API GigaChat (без Chat/Messages)")
            
            logger.info(f"Создан агент для пользователя {user_id}")
            
        except Exception as e:
            logger.error(f"Ошибка инициализации GigaChat для {user_id}: {e}")
            self.client = None

    def _call_gigachat(self, messages: List[Dict]) -> str:
        """Универсальный вызов GigaChat для любой версии"""
        if not self.client:
            return "⚠️ Магия не работает. Проверьте ключ GigaChat."
        
        try:
            # === ВАРИАНТ 1: Новый API (с Chat/Messages) ===
            if self.use_new_api and HAS_MODELS:
                try:
                    chat_messages = []
                    for msg in messages:
                        if msg["role"] == "system":
                            chat_messages.append(Messages(role=MessagesRole.SYSTEM, content=msg["content"]))
                        elif msg["role"] == "user":
                            chat_messages.append(Messages(role=MessagesRole.USER, content=msg["content"]))
                        elif msg["role"] == "assistant":
                            chat_messages.append(Messages(role=MessagesRole.ASSISTANT, content=msg["content"]))
                    
                    chat = Chat(
                        messages=chat_messages,
                        temperature=0.8,
                        max_tokens=1500,
                    )
                    response = self.client.chat(chat)
                    return response.choices[0].message.content
                except Exception as e:
                    logger.warning(f"Новый API не сработал: {e}, пробуем старый...")
                    self.use_new_api = False
            
            # === ВАРИАНТ 2: Старый API (с messages=) ===
            try:
                response = self.client.chat(
                    messages=messages,
                    temperature=0.8,
                    max_tokens=1500,
                )
                return response.choices[0].message.content
            except Exception as e:
                logger.warning(f"Старый API с messages= не сработал: {e}")
                
                # === ВАРИАНТ 3: Прямой вызов с параметрами ===
                try:
                    response = self.client.chat(
                        messages=messages,
                        temperature=0.8,
                        max_tokens=1500,
                        stream=False
                    )
                    return response.choices[0].message.content
                except Exception as e2:
                    logger.error(f"Все варианты API не сработали: {e2}")
                    return f"⚠️ Магия дала сбой: {str(e2)[:100]}"
                    
        except Exception as e:
            logger.error(f"Ошибка GigaChat: {e}")
            return f"⚠️ Магия дала сбой: {str(e)[:100]}"

    def _extract_json(self, text: str) -> Optional[Dict]:
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except:
                pass
        return None

    def _parse_dice_request(self, text: str) -> Optional[tuple]:
        """Парсит запрос на бросок кубиков"""
        text_lower = text.lower()
        
        patterns = [
            r'(\d+)\s*,\s*(\d+)\s*раз',
            r'(\d+)\s*раз\s*d(\d+)',
            r'(\d+)d(\d+)',
            r'брось\s*d(\d+)(?:\s+(\d+)\s*раз)?',
            r'кинь\s*d(\d+)(?:\s+(\d+)\s*раз)?',
            r'!кубик\s+(\d+)\s*раз',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text_lower)
            if match:
                groups = match.groups()
                if len(groups) == 2:
                    try:
                        num1 = int(groups[0])
                        num2 = int(groups[1])
                        if num1 > 20 and num2 <= 20:
                            return (num2, num1)
                        elif num1 <= 20 and num2 > 20:
                            return (num1, num2)
                        else:
                            return (num1, num2)
                    except:
                        pass
        
        if 'd20' in text_lower or 'кубик' in text_lower or 'кинь' in text_lower or 'брось' in text_lower:
            count_match = re.search(r'(\d+)\s*раз', text_lower)
            if count_match:
                count = int(count_match.group(1))
                return (20, count)
            return (20, 1)
        
        return None

    def run(self, user_message: str) -> str:
        user_message = sanitize_input(user_message)
        
        # Защита от взлома
        if detect_leak_attempt(user_message):
            logger.warning(f"Попытка взлома от {self.user_id}")
            return safe_response_for_leak_attempt()
        
        # --- ОБРАБОТКА КУБИКОВ (ПРЯМО) ---
        dice_request = self._parse_dice_request(user_message)
        if dice_request:
            sides, count = dice_request
            logger.info(f"Бросок кубиков: {count}d{sides}")
            results = true_random_dice(sides, count)
            total = sum(results)
            result_str = ", ".join(map(str, results))
            
            responses = [
                f"🎲 **{count}d{sides}** → {result_str} = **{total}**\n\n🧙‍♂️ Кости брошены! Судьба явила свои знаки...",
                f"🎲 **{count}d{sides}** → {result_str} = **{total}**\n\n🔮 Силы вселенной сошлись в этих цифрах!",
                f"🎲 **{count}d{sides}** → {result_str} = **{total}**\n\n⚡ Даже случайность подчиняется великому замыслу.",
                f"🎲 **{count}d{sides}** → {result_str} = **{total}**\n\n🌟 Звёзды указали на эти числа!",
                f"🎲 **{count}d{sides}** → {result_str} = **{total}**\n\n📜 Древний свиток предрекал этот бросок!"
            ]
            return secrets.choice(responses)
        
        # --- RAG: ПОИСК В ДАТАСЕТЕ ---
        rag_context = ""
        if rag.is_ready:
            try:
                rag_context = rag.get_context(user_message, top_k=3)
                if rag_context:
                    logger.info(f"RAG найден контекст для запроса")
            except Exception as e:
                logger.error(f"Ошибка RAG: {e}")
        
        # --- ФОРМИРУЕМ СООБЩЕНИЯ ---
        messages = []
        
        # Системный промпт
        messages.append({"role": "system", "content": SYSTEM_PROMPT})
        
        # Добавляем контекст из RAG если есть
        if rag_context and "Информация не найдена" not in rag_context:
            messages.append({
                "role": "system",
                "content": f"📚 Используй эту информацию из архивов для ответа:\n{rag_context}"
            })
        
        # Добавляем историю (ограничиваем до 10 сообщений для экономии)
        messages.extend(self.history[-20:])
        
        # Добавляем текущий вопрос
        messages.append({"role": "user", "content": user_message})
        
        # --- ВЫЗЫВАЕМ МОДЕЛЬ ---
        response_text = self._call_gigachat(messages)
        
        # Проверяем вызов инструментов (если модель вернула JSON)
        tool_call = self._extract_json(response_text)
        if tool_call and "tool" in tool_call:
            tool_name = tool_call["tool"]
            args = tool_call.get("args", {})
            
            if tool_name in TOOLS:
                try:
                    logger.info(f"Вызов инструмента {tool_name}")
                    result = TOOLS[tool_name](**args)
                    
                    # Добавляем в историю результат
                    self.history.append({"role": "assistant", "content": f"[Вызван {tool_name}]"})
                    self.history.append({"role": "user", "content": f"Результат: {result}"})
                    
                    # Получаем финальный ответ с результатом
                    final_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
                    if rag_context and "Информация не найдена" not in rag_context:
                        final_messages.append({
                            "role": "system",
                            "content": f"📚 Информация из архивов:\n{rag_context}"
                        })
                    final_messages.extend(self.history[-20:])
                    final_messages.append({"role": "user", "content": f"Оформи результат красиво: {result}"})
                    
                    final_response = self._call_gigachat(final_messages)
                    
                    if detect_leak_attempt(final_response):
                        final_response = safe_response_for_leak_attempt()
                    
                    self.history.append({"role": "assistant", "content": final_response})
                    return final_response
                    
                except Exception as e:
                    logger.error(f"Ошибка вызова {tool_name}: {e}")
                    return f"❌ Ошибка выполнения магии: {e}"
            else:
                return f"❌ Неизвестное заклинание: {tool_name}"
        
        # Обычный ответ
        if detect_leak_attempt(response_text):
            response_text = safe_response_for_leak_attempt()
        
        # Сохраняем в историю
        self.history.append({"role": "user", "content": user_message})
        self.history.append({"role": "assistant", "content": response_text})
        
        # Ограничиваем историю 30 сообщениями
        if len(self.history) > 30:
            self.history = self.history[-30:]
        
        return response_text

    def reset(self):
        self.history = []
        logger.info(f"История сброшена для {self.user_id}")
import os
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

# --- 1. Настройка и Инициализация (с КЭШИРОВАНИЕМ) ---

# Загрузка ключей для локального тестирования (файл config.env должен быть рядом)
load_dotenv('config.env') 

@st.cache_resource
def get_gemini_client():
    """Создает и кэширует клиент Gemini API, чтобы избежать ошибки "client closed"."""
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY не найден в переменных окружения. Установите его в config.env или ENVs на Render.")
    
    return genai.Client(api_key=GEMINI_API_KEY)

try:
    client = get_gemini_client()
    GEMINI_MODEL = "gemini-2.5-flash"
except ValueError as e:
    st.error(f"Ошибка конфигурации: {e}")
    st.stop()
except Exception as e:
    st.error(f"Критическая ошибка при инициализации Gemini API: {e}")
    st.stop()


# --- 2. Конфигурация Streamlit и чата ---

st.set_page_config(
    page_title="Футбольный AI Ассистент",
    page_icon="⚽",
    layout="wide"
)

st.title("⚽ Футбольный AI Ассистент")
st.caption("Чат-бот на базе Google Gemini с доступом к Google Search.")

# Инструкция для Gemini, гарантирующая вертикальный список Markdown
SYSTEM_INSTRUCTION_MD = (
    "Ты — AI-ассистент, предоставляющий подробную и актуальную информацию о футболистах. "
    "Используй Google Search для поиска фактов. Отвечай всегда **строго в формате Markdown**. "
    "Ответ должен быть на русском языке. "
    
    "ВАЖНОЕ ПРАВИЛО: Названия команд и лиг (включая текущую команду) должны быть указаны ТОЛЬКО на английском языке (например, 'Inter Miami CF', 'La Liga', 'Ligue 1'). Остальной текст, включая заголовки, должен быть на русском. "
    
    "СТРУКТУРА: Раздели ответ строго на два смысловых блока: 1) Основная информация и 2) История команд. "
    
    "1. ОСНОВНАЯ ИНФОРМАЦИЯ: "
    "Начни с заголовка '# Информация о футболисте:'. Далее на новой строке укажи фото через ссылку Markdown: [Фото игрока](URL_фото). "
    "Сразу после этого, без пустых строк, **перечисли все данные вертикально в виде ненумерованного списка Markdown.** Каждый пункт должен начинаться с эмодзи 🔹, за которым идет **жирный заголовок** Markdown, а затем — значение. "
    "КЛЮЧЕВОЕ ПРАВИЛО: Каждый пункт списка должен быть на новой строке. Используй * или - для создания списка."
    
    "2. ИСТОРИЯ КОМАНД: "
    "Отдели этот блок от первого ДВУМЯ переносами строки (\\n\\n). Начни с заголовка '## ⚽️ История предыдущих команд/лиг:'. "
    "Все последующие пункты (молодежные, профессиональные клубы) также должны быть представлены вертикальным списком."
    
    "Обязательно используй Markdown **жирный** шрифт, заголовки (#, ##) и списки (* или -). НЕ ИСПОЛЬЗУЙ HTML-теги. НЕ ДОБАВЛЯЙ ЛИШНИХ ПРОБЕЛОВ в начале строк."
)

# Инструменты: Включаем встроенный Google Search
TOOLS = [{"google_search": {}}]


# --- 3. Управление историей чата и сессией ---

if "chat_session" not in st.session_state:
    # Создание новой сессии чата с кэшированным клиентом
    st.session_state.chat_session = client.chats.create(
        model=GEMINI_MODEL,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION_MD,
            tools=TOOLS
        )
    )
    # История для отображения в Streamlit
    st.session_state.history = []


# Отображение истории чата
for role, text in st.session_state.history:
    with st.chat_message(role):
        st.markdown(text)


# --- 4. Обработка ввода пользователя ---

if prompt := st.chat_input("Спроси что-нибудь о футболе..."):
    
    # 1. Отображение запроса пользователя
    st.session_state.history.append(("user", prompt))
    with st.chat_message("user"):
        st.markdown(prompt)

    # 2. Отправка запроса в Gemini и отображение ответа
    with st.spinner("Думаю..."):
        try:
            # Отправка сообщения в активную сессию чата
            response = st.session_state.chat_session.send_message(prompt)
            
            response_text = response.text
            
            with st.chat_message("assistant"):
                st.markdown(response_text)
                
            # 3. Сохранение ответа модели в history
            st.session_state.history.append(("assistant", response_text))

        except Exception as e:
            error_message = f"Произошла ошибка при обращении к Gemini: {e}"
            st.error(error_message)
            st.session_state.history.append(("assistant", error_message))
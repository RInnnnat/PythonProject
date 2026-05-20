import os
import sys
import django
import telebot
import re
from telebot import types  # Батырмалармен жұмыс істеу үшін
from deep_translator import GoogleTranslator
from dotenv import load_dotenv  # 1. ЕҢ БІРІНШІ: .env-ті оқитын кітапхананы шақырамыз

# 2. Осы функция .env файлының ішіндегі жазуларды жүктеп алады
load_dotenv()

# Django жолын қосу
sys.path.append(os.path.join(os.path.dirname(__file__), "mysite"))

# Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mysite.settings')
django.setup()

from botapp.models import UserQuery

# 3. ЕНДІ ТОКЕНДІ ТІКЕЛЕЙ ЖАЗБАЙМЫЗ. Оны файлдан оқып аламыз:
TOKEN = os.getenv("BOT_TOKEN")  # .env ішіндегі BOT_TOKEN деген жазуды тауып алады
bot = telebot.TeleBot(TOKEN)


# OOP класс (Аударма логикасы және қателерді өңдеу)
class Translator:
    def translate(self, word):
        try:
            result = GoogleTranslator(source='en', target='ru').translate(word)
            if not result:
                return "Аударма табылмады."
            return result
        except Exception as e:
            return f"Қате орын алды: Интернет қосылымын немесе Серверді тексеріңіз. ({str(e)})"


translator = Translator()


# Тек ағылшын әріптерін тексеруге арналған Regex
def is_valid(word):
    return bool(re.match("^[a-zA-Z]+$", word))


# Басты батырмаларды шығаратын функция
def get_main_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton("ℹ️ Көмек")
    btn2 = types.KeyboardButton("🤖 Жоба туралы")
    btn3 = types.KeyboardButton("📜 Іздеу тарихы")
    btn4 = types.KeyboardButton("📊 Статистика")
    btn5 = types.KeyboardButton("🗑️ Тарихты тазалау")

    markup.add(btn1, btn2)
    markup.add(btn3, btn4)
    markup.add(btn5)
    return markup


# Бұрын ізделген сөздерді сақтауға арналған тізім
used_words = []


# 1. START КОМАНДАСЫ
@bot.message_handler(commands=['start'])
def start(message):
    text = """
👋 Сәлем! Мен ағылшын-орыс сөздік чат-ботымын.

Төмендегі дайын батырмаларды қолдана аласыз немесе маған тікелей ағылшынша сөз жаза аласыз:
"""
    bot.send_message(message.chat.id, text, reply_markup=get_main_keyboard())


# 2. HELP КОМАНДАСЫ
@bot.message_handler(commands=['help'])
def help_command(message):
    text = """
ℹ️ **Нұсқаулық:**
1. Ботқа тек ағылшын тіліндегі сөздерді жіберіңіз (мысалы: apple, hello, world).
2. Бот оны автоматты түрде орыс тіліне аударып береді.
3. Іздеген сөздеріңіз дерекқорда сақталады. Тарихты көру үшін **📜 Іздеу тарихы** батырмасын басыңыз.
"""
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=get_main_keyboard())


# 3. ABOUT КОМАНДАСЫ
@bot.message_handler(commands=['about'])
def about_command(message):
    text = """
🤖 **Жоба туралы:**
- **Пән:** Python бағдарламалау тілі
- **Технологиялар:** Python, Django ORM, SQLite, Telegram Bot API, deep-translator.
- **Мақсаты:** Сөздерді жылдам аудару және пайдаланушының іздеу тарихын сақтау.
"""
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=get_main_keyboard())


# 4. HISTORY КОМАНДАСЫ
@bot.message_handler(commands=['history'])
def history_command(message):
    history_list = UserQuery.objects.filter(user_id=str(message.chat.id))

    if history_list.exists():
        result = "📜 **Сіздің іздеген сөздеріңіздің тарихы:**\n\n"
        for idx, i in enumerate(history_list, 1):
            result += f"{idx}. {i.text}\n"
        bot.send_message(message.chat.id, result, parse_mode="Markdown", reply_markup=get_main_keyboard())
    else:
        bot.send_message(message.chat.id, "❌ Тіпті бірде-бір сөз ізделмеген. Тарихыңыз бос.",
                         reply_markup=get_main_keyboard())


# 5. STATS КОМАНДАСЫ
@bot.message_handler(commands=['stats'])
def stats_command(message):
    count = UserQuery.objects.filter(user_id=str(message.chat.id)).count()
    text = f"""
📊 **Сіздің статистикаңыз:**
- Жалпы ізделген сөздер саны: *{count}*
- Бұл сессияда қайталанған сөздер саны: *{len(used_words)}*
"""
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=get_main_keyboard())


# 6. CLEAR КОМАНДАСЫ
@bot.message_handler(commands=['clear'])
def clear_history_command(message):
    UserQuery.objects.filter(user_id=str(message.chat.id)).delete()
    used_words.clear()
    bot.send_message(message.chat.id, "🗑️ Сіздің барлық іздеу тарихыңыз дерекқордан сәтті өшірілді!",
                     reply_markup=get_main_keyboard())


# НЕГІЗГІ ЛОГИКА МЕН МӘТІНДІ ӨҢДЕУ
@bot.message_handler(func=lambda message: True)
def handle(message):
    word = message.text.strip()
    word_lower = word.lower()

    # Батырмалар мәтінін тексеру
    if word == "ℹ️ Көмек":
        help_command(message)
        return
    elif word == "🤖 Жоба туралы":
        about_command(message)
        return
    elif word == "📜 Іздеу тарихы":
        history_command(message)
        return
    elif word == "📊 Статистика":
        stats_command(message)
        return
    elif word == "🗑️ Тарихты тазалау":
        clear_history_command(message)
        return

    # Типтік сұрақтар мен диалогтар (10-15 сұрақ талабы үшін)
    greetings = ["сәлем", "салем", "привет", "hello", "hi", "қалайсың", "калайсын"]
    thanks_words = ["рахмет", "спасибо", "thank you", "thanks"]
    bye_words = ["сау бол", "пока", "goodbye", "bye"]
    creator_words = ["кім жасады", "автор", "создатель", "кто создатель", "авторы кім"]

    if word_lower in greetings:
        bot.send_message(message.chat.id, "👋 Сәлем! Қалыңыз қалай? Аударғыңыз келетін ағылшынша сөзді жазыңыз.",
                         reply_markup=get_main_keyboard())
        return
    elif word_lower in thanks_words:
        bot.send_message(message.chat.id, "😇 Оқасы жоқ! Сізге көмектескеніме қуаныштымын.",
                         reply_markup=get_main_keyboard())
        return
    elif word_lower in bye_words:
        bot.send_message(message.chat.id, "👋 Сау болыңыз! Жаңа сөздер үйрену үшін қайта келіңіз.",
                         reply_markup=get_main_keyboard())
        return
    elif word_lower in creator_words:
        bot.send_message(message.chat.id,
                         "👨‍💻 Мені Python бағдарламалау пәнінің финальдық жобасы ретінде студент жасап шығарды.",
                         reply_markup=get_main_keyboard())
        return

    # Қателерді өңдеу
    if not word:
        bot.send_message(message.chat.id, "⚠️ Өтінемін, бос хабарлама жібермеңіз. Сөз енгізіңіз.",
                         reply_markup=get_main_keyboard())
        return

    if word.startswith("/"):
        bot.send_message(message.chat.id, "❌ Белгісіз команда. Қолжетімді командаларды көру үшін /start басыңыз.",
                         reply_markup=get_main_keyboard())
        return

    if not is_valid(word_lower):
        bot.send_message(message.chat.id, "⚠️ Қате енгізу! Тек ағылшын әріптерін ғана қолданыңыз (A-Z, a-z).",
                         reply_markup=get_main_keyboard())
        return

    # Алгоритм: Қайталанған сөздер
    if word_lower in used_words:
        bot.send_message(message.chat.id, "🔄 Бұл сөзді жаңа ғана іздедіңіз, бірақ мен сізге қайтадан аударып беремін.")
    else:
        used_words.append(word_lower)

    # Дерекқорға (Database) сақтау
    try:
        UserQuery.objects.create(user_id=str(message.chat.id), text=word_lower)
    except Exception as db_error:
        print(f"Дерекқорға жазуда қате: {db_error}")

    # API арқылы аудару
    result = translator.translate(word_lower)
    bot.send_message(message.chat.id, f"📝 **Сөз:** {word_lower}\n🔄 **Аудармасы:** {result}", parse_mode="Markdown",
                     reply_markup=get_main_keyboard())


print("Бот сәтті іске қосылды... (Bot started)")
bot.infinity_polling()
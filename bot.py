import asyncio
import json
import random
import sys
from pathlib import Path
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile

# ============================================
# ЗАГРУЗКА ТОКЕНА
# ============================================
env_path = Path(__file__).parent / '.env'

if not env_path.exists():
    print(f"❌ Файл .env не найден: {env_path}")
    sys.exit(1)

BOT_TOKEN = None
with open(env_path, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line.startswith('BOT_TOKEN=') and not line.startswith('#'):
            BOT_TOKEN = line.split('=', 1)[1].strip()
            break

if not BOT_TOKEN:
    print("❌ Токен не найден!")
    sys.exit(1)

print(f"✅ Токен загружен")

# ============================================
# ЗАГРУЗКА ВОПРОСОВ ПДД
# ============================================
QUESTIONS_FILE = Path(__file__).parent / 'questions.json'

if not QUESTIONS_FILE.exists():
    demo_questions = [
        {
            "id": 1,
            "question": "Разрешено ли Вам выполнить разворот в этом месте?",
            "options": ["Разрешено", "Разрешено только при видимости более 100м", "Запрещено"],
            "answer": 2,
            "explanation": "Разворот запрещён на мостах, путепроводах, эстакадах и под ними."
        },
        {
            "id": 2,
            "question": "Какие из указанных знаков запрещают движение водителям мопедов?",
            "options": ["Только А", "Только Б", "А и Б", "Все"],
            "answer": 3,
            "explanation": "Все знаки запрещают движение водителям мопедов."
        },
        {
            "id": 3,
            "question": "В каком случае Вы должны уступить дорогу трамваю?",
            "options": ["При повороте налево", "При движении прямо", "В обоих случаях"],
            "answer": 0,
            "explanation": "При повороте налево трамвай имеет преимущество."
        },
        {
            "id": 4,
            "question": "Что означает мигание зелёного сигнала светофора?",
            "options": ["Неисправность", "Скоро жёлтый", "Движение запрещено"],
            "answer": 1,
            "explanation": "Мигающий зелёный сигнал разрешает движение и предупреждает о скорой смене сигнала."
        },
        {
            "id": 5,
            "question": "Разрешена ли Вам остановка в указанном месте?",
            "options": ["Разрешена", "Запрещена", "Разрешена только для посадки/высадки"],
            "answer": 1,
            "explanation": "Остановка запрещена ближе 15 метров от остановки маршрутных ТС."
        },
        {
            "id": 6,
            "question": "В каких направлениях Вам разрешено продолжить движение?",
            "options": ["Только прямо", "Прямо и налево", "Прямо, налево и в обратном"],
            "answer": 1,
            "explanation": "Знак 4.1.1 «Движение прямо» разрешает движение только прямо."
        },
        {
            "id": 7,
            "question": "Кто из водителей нарушает правила остановки?",
            "options": ["Только А", "Только Б", "Оба нарушают", "Оба не нарушают"],
            "answer": 2,
            "explanation": "Остановка запрещена на пешеходном переходе и ближе 5м перед ним."
        }
    ]
    with open(QUESTIONS_FILE, 'w', encoding='utf-8') as f:
        json.dump(demo_questions, f, ensure_ascii=False, indent=2)
    print("✅ Создан файл questions.json")

with open(QUESTIONS_FILE, 'r', encoding='utf-8') as f:
    pdd_questions = json.load(f)

print(f"✅ Загружено {len(pdd_questions)} вопросов ПДД")

# ============================================
# ЗАГРУЗКА ДОРОЖНЫХ ЗНАКОВ
# ============================================
SIGNS_FILE = Path(__file__).parent / 'signs.json'

if not SIGNS_FILE.exists():
    demo_signs = [
        {
            "id": 1,
            "image": "signs/stop.jpg",
            "options": ["Уступи дорогу", "Движение без остановки запрещено", "Остановка запрещена", "Стоп"],
            "answer": 1,
            "explanation": "Знак 2.5 «Движение без остановки запрещено» (STOP)."
        },
        {
            "id": 2,
            "image": "signs/glavnaya.jpg",
            "options": ["Главная дорога", "Автомагистраль", "Дорога для автомобилей", "Преимущество"],
            "answer": 0,
            "explanation": "Знак 2.1 «Главная дорога»."
        },
        {
            "id": 3,
            "image": "signs/ustupi.jpg",
            "options": ["Уступи дорогу", "Проезд без остановки запрещён", "Движение запрещено", "Опасность"],
            "answer": 0,
            "explanation": "Знак 2.4 «Уступите дорогу»."
        },
        {
            "id": 4,
            "image": "signs/kirpich.jpg",
            "options": ["Въезд запрещён", "Движение запрещено", "Проезд закрыт", "Кирпич"],
            "answer": 0,
            "explanation": "Знак 3.1 «Въезд запрещён» («кирпич»)."
        },
        {
            "id": 5,
            "image": "signs/peshehod.jpg",
            "options": ["Пешеходный переход", "Пешеходная дорожка", "Движение пешеходов", "Осторожно, пешеходы"],
            "answer": 0,
            "explanation": "Знак 5.19.1 «Пешеходный переход»."
        },
        {
            "id": 6,
            "image": "signs/ostanovka_zapreshena.jpg",
            "options": ["Стоянка запрещена", "Остановка запрещена", "Парковка", "Стоянка и остановка"],
            "answer": 1,
            "explanation": "Знак 3.27 «Остановка запрещена»."
        },
        {
            "id": 7,
            "image": "signs/obgon_zapreshen.jpg",
            "options": ["Обгон запрещён", "Обгон грузовикам запрещён", "Ограничение скорости", "Дистанция"],
            "answer": 0,
            "explanation": "Знак 3.20 «Обгон запрещён»."
        }
    ]
    with open(SIGNS_FILE, 'w', encoding='utf-8') as f:
        json.dump(demo_signs, f, ensure_ascii=False, indent=2)
    print("✅ Создан файл signs.json")

with open(SIGNS_FILE, 'r', encoding='utf-8') as f:
    signs_questions = json.load(f)

print(f"✅ Загружено {len(signs_questions)} дорожных знаков")

# ============================================
# НАСТРОЙКИ ЭКЗАМЕНОВ
# ============================================
PDD_EXAM_COUNT = 5           # Вопросов в экзамене ПДД
SIGNS_EXAM_COUNT = 5         # Вопросов в экзамене по знакам
UNIFIED_PDD_COUNT = 3        # Вопросов ПДД в едином экзамене
UNIFIED_SIGNS_COUNT = 3      # Вопросов по знакам в едином экзамене

# ============================================
# ИНИЦИАЛИЗАЦИЯ БОТА
# ============================================
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)


# Состояния для ПДД (тренировка)
class PddTrainingStates(StatesGroup):
    waiting_for_answer = State()

# Состояния для ПДД (экзамен)
class PddExamStates(StatesGroup):
    waiting_for_answer = State()

# Состояния для Знаков (тренировка)
class SignsTrainingStates(StatesGroup):
    waiting_for_answer = State()

# Состояния для Знаков (экзамен)
class SignsExamStates(StatesGroup):
    waiting_for_answer = State()

# Состояния для Единого экзамена
class UnifiedExamStates(StatesGroup):
    waiting_for_answer = State()


def get_keyboard(options: list, prefix: str = "answer") -> InlineKeyboardMarkup:
    buttons = []
    for i, option in enumerate(options):
        buttons.append([InlineKeyboardButton(text=option, callback_data=f"{prefix}_{i}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ============================================
# УНИВЕРСАЛЬНАЯ ОТПРАВКА ВОПРОСА
# ============================================
async def send_question(message: types.Message, question: dict, keyboard: InlineKeyboardMarkup, question_number: str = "", is_sign: bool = False):
    if is_sign:
        caption = f"{question_number}❓ Что это за знак?"
    else:
        caption = f"{question_number}{question['question']}"
    
    if 'image' in question and question['image']:
        image_path = Path(__file__).parent / question['image']
        
        if image_path.exists():
            photo = FSInputFile(image_path)
            await message.answer_photo(
                photo=photo,
                caption=caption,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
        else:
            await message.answer(
                caption + f"\n\n⚠️ Картинка не найдена",
                reply_markup=keyboard,
                parse_mode="HTML"
            )
    else:
        await message.answer(caption, reply_markup=keyboard, parse_mode="HTML")


# ============================================
# ГЛАВНОЕ МЕНЮ
# ============================================
@dp.message(CommandStart())
async def start_command(message: types.Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Тренировка ПДД", callback_data="pdd_training")],
        [InlineKeyboardButton(text="📝 Экзамен ПДД", callback_data="pdd_exam")],
        [InlineKeyboardButton(text="🛑 Тренировка по знакам", callback_data="signs_training")],
        [InlineKeyboardButton(text="🛑 Экзамен по знакам", callback_data="signs_exam")],
        [InlineKeyboardButton(text="🎓 ЕДИНЫЙ ЭКЗАМЕН", callback_data="unified_exam")],
    ])
    await message.answer(
        f"🚦 <b>ПДД Бот</b>\n\n"
        f"Привет, {message.from_user.full_name}!\n\n"
        f"Выберите режим:",
        reply_markup=kb,
        parse_mode="HTML"
    )


@dp.callback_query(F.data == "menu")
async def menu_callback(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Тренировка ПДД", callback_data="pdd_training")],
        [InlineKeyboardButton(text="📝 Экзамен ПДД", callback_data="pdd_exam")],
        [InlineKeyboardButton(text="🛑 Тренировка по знакам", callback_data="signs_training")],
        [InlineKeyboardButton(text="🛑 Экзамен по знакам", callback_data="signs_exam")],
        [InlineKeyboardButton(text="🎓 ЕДИНЫЙ ЭКЗАМЕН", callback_data="unified_exam")],
    ])
    await callback.message.edit_text(
        f"🚦 <b>ПДД Бот</b> - Главное меню\n\n"
        f"Выберите режим:",
        reply_markup=kb,
        parse_mode="HTML"
    )
    await callback.answer()


# ============================================
# ТРЕНИРОВКА ПДД
# ============================================
@dp.callback_query(F.data == "pdd_training")
async def pdd_training_start(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    question = random.choice(pdd_questions)
    
    await state.update_data(
        correct=question['answer'],
        explanation=question.get('explanation', '')
    )
    await state.set_state(PddTrainingStates.waiting_for_answer)
    
    kb = get_keyboard(question['options'], prefix="pdd_train")
    await send_question(callback.message, question, kb, question_number="📋 <b>Тренировка ПДД</b>\n\n", is_sign=False)
    await callback.answer()


@dp.callback_query(PddTrainingStates.waiting_for_answer, F.data.startswith("pdd_train_"))
async def process_pdd_training_answer(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    correct = data['correct']
    explanation = data.get('explanation', '')
    selected = int(callback.data.split("_")[-1])
    
    options = callback.message.reply_markup.inline_keyboard
    selected_text = options[selected][0].text
    correct_text = options[correct][0].text
    
    if selected == correct:
        result = f"✅ <b>Правильно!</b>\n\nВаш ответ: {selected_text}"
    else:
        result = f"❌ <b>Неправильно</b>\n\nВаш ответ: {selected_text}\nПравильный: {correct_text}"
    
    if explanation:
        result += f"\n\n💡 <i>{explanation}</i>"
    
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(result, parse_mode="HTML")
    await state.clear()
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➡️ Следующий вопрос", callback_data="pdd_training")],
        [InlineKeyboardButton(text="🏠 В меню", callback_data="menu")]
    ])
    await callback.message.answer("Выберите действие:", reply_markup=kb)
    await callback.answer()


# ============================================
# ЭКЗАМЕН ПДД
# ============================================
@dp.callback_query(F.data == "pdd_exam")
async def pdd_exam_start(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    
    count = min(PDD_EXAM_COUNT, len(pdd_questions))
    exam_questions = random.sample(pdd_questions, count)
    
    await state.update_data(
        exam_questions=exam_questions,
        current_index=0,
        score=0
    )
    await state.set_state(PddExamStates.waiting_for_answer)
    await send_pdd_exam_question(callback.message, state)
    await callback.answer()


async def send_pdd_exam_question(message: types.Message, state: FSMContext):
    data = await state.get_data()
    exam_questions = data['exam_questions']
    idx = data['current_index']
    total = len(exam_questions)
    
    if idx < total:
        question = exam_questions[idx]
        await state.update_data(correct=question['answer'])
        
        kb = get_keyboard(question['options'], prefix="pdd_exam")
        question_number = f"📝 <b>Экзамен ПДД</b> | Вопрос {idx + 1} из {total}\n\n"
        await send_question(message, question, kb, question_number=question_number, is_sign=False)
    else:
        await finish_pdd_exam(message, state)


async def finish_pdd_exam(message: types.Message, state: FSMContext):
    data = await state.get_data()
    total = len(data['exam_questions'])
    score = data['score']
    passed = score >= total * 0.8
    
    if passed:
        result = "🎉 <b>ЭКЗАМЕН ПДД СДАН!</b>"
    else:
        result = "😔 <b>ЭКЗАМЕН ПДД НЕ СДАН</b>"
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Попробовать снова", callback_data="pdd_exam")],
        [InlineKeyboardButton(text="📋 Тренировка ПДД", callback_data="pdd_training")],
        [InlineKeyboardButton(text="🏠 В меню", callback_data="menu")]
    ])
    
    await message.answer(
        f"{result}\n\n"
        f"📊 Правильных ответов: {score} из {total}\n"
        f"📈 Процент: {score * 100 // total}%",
        reply_markup=kb,
        parse_mode="HTML"
    )
    await state.clear()


@dp.callback_query(PddExamStates.waiting_for_answer, F.data.startswith("pdd_exam_"))
async def process_pdd_exam_answer(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    correct = data['correct']
    selected = int(callback.data.split("_")[-1])
    
    score = data['score']
    if selected == correct:
        score += 1
    
    await state.update_data(
        score=score,
        current_index=data['current_index'] + 1
    )
    
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer()
    await send_pdd_exam_question(callback.message, state)


# ============================================
# ТРЕНИРОВКА ПО ЗНАКАМ
# ============================================
@dp.callback_query(F.data == "signs_training")
async def signs_training_start(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    question = random.choice(signs_questions)
    
    await state.update_data(
        correct=question['answer'],
        explanation=question.get('explanation', '')
    )
    await state.set_state(SignsTrainingStates.waiting_for_answer)
    
    kb = get_keyboard(question['options'], prefix="signs_train")
    await send_question(callback.message, question, kb, question_number="🛑 <b>Тренировка по знакам</b>\n\n", is_sign=True)
    await callback.answer()


@dp.callback_query(SignsTrainingStates.waiting_for_answer, F.data.startswith("signs_train_"))
async def process_signs_training_answer(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    correct = data['correct']
    explanation = data.get('explanation', '')
    selected = int(callback.data.split("_")[-1])
    
    options = callback.message.reply_markup.inline_keyboard
    selected_text = options[selected][0].text
    correct_text = options[correct][0].text
    
    if selected == correct:
        result = f"✅ <b>Правильно!</b>\n\nВаш ответ: {selected_text}"
    else:
        result = f"❌ <b>Неправильно</b>\n\nВаш ответ: {selected_text}\nПравильный: {correct_text}"
    
    if explanation:
        result += f"\n\n💡 <i>{explanation}</i>"
    
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(result, parse_mode="HTML")
    await state.clear()
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➡️ Следующий знак", callback_data="signs_training")],
        [InlineKeyboardButton(text="🏠 В меню", callback_data="menu")]
    ])
    await callback.message.answer("Выберите действие:", reply_markup=kb)
    await callback.answer()


# ============================================
# ЭКЗАМЕН ПО ЗНАКАМ
# ============================================
@dp.callback_query(F.data == "signs_exam")
async def signs_exam_start(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    
    count = min(SIGNS_EXAM_COUNT, len(signs_questions))
    exam_questions = random.sample(signs_questions, count)
    
    await state.update_data(
        exam_questions=exam_questions,
        current_index=0,
        score=0
    )
    await state.set_state(SignsExamStates.waiting_for_answer)
    await send_signs_exam_question(callback.message, state)
    await callback.answer()


async def send_signs_exam_question(message: types.Message, state: FSMContext):
    data = await state.get_data()
    exam_questions = data['exam_questions']
    idx = data['current_index']
    total = len(exam_questions)
    
    if idx < total:
        question = exam_questions[idx]
        await state.update_data(correct=question['answer'])
        
        kb = get_keyboard(question['options'], prefix="signs_exam")
        question_number = f"🛑 <b>Экзамен по знакам</b> | Вопрос {idx + 1} из {total}\n\n"
        await send_question(message, question, kb, question_number=question_number, is_sign=True)
    else:
        await finish_signs_exam(message, state)


async def finish_signs_exam(message: types.Message, state: FSMContext):
    data = await state.get_data()
    total = len(data['exam_questions'])
    score = data['score']
    passed = score >= total * 0.8
    
    if passed:
        result = "🎉 <b>ЭКЗАМЕН ПО ЗНАКАМ СДАН!</b>"
    else:
        result = "😔 <b>ЭКЗАМЕН ПО ЗНАКАМ НЕ СДАН</b>"
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Попробовать снова", callback_data="signs_exam")],
        [InlineKeyboardButton(text="🛑 Тренировка по знакам", callback_data="signs_training")],
        [InlineKeyboardButton(text="🏠 В меню", callback_data="menu")]
    ])
    
    await message.answer(
        f"{result}\n\n"
        f"📊 Правильных ответов: {score} из {total}\n"
        f"📈 Процент: {score * 100 // total}%",
        reply_markup=kb,
        parse_mode="HTML"
    )
    await state.clear()


@dp.callback_query(SignsExamStates.waiting_for_answer, F.data.startswith("signs_exam_"))
async def process_signs_exam_answer(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    correct = data['correct']
    selected = int(callback.data.split("_")[-1])
    
    score = data['score']
    if selected == correct:
        score += 1
    
    await state.update_data(
        score=score,
        current_index=data['current_index'] + 1
    )
    
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer()
    await send_signs_exam_question(callback.message, state)


# ============================================
# ЕДИНЫЙ ЭКЗАМЕН (ПДД + ЗНАКИ)
# ============================================
@dp.callback_query(F.data == "unified_exam")
async def unified_exam_start(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    
    # Выбираем вопросы ПДД
    pdd_count = min(UNIFIED_PDD_COUNT, len(pdd_questions))
    pdd_exam = random.sample(pdd_questions, pdd_count)
    for q in pdd_exam:
        q['type'] = 'pdd'
    
    # Выбираем знаки
    signs_count = min(UNIFIED_SIGNS_COUNT, len(signs_questions))
    signs_exam = random.sample(signs_questions, signs_count)
    for q in signs_exam:
        q['type'] = 'sign'
    
    # Объединяем и перемешиваем
    all_questions = pdd_exam + signs_exam
    random.shuffle(all_questions)
    
    await state.update_data(
        exam_questions=all_questions,
        current_index=0,
        score=0,
        pdd_score=0,
        signs_score=0
    )
    await state.set_state(UnifiedExamStates.waiting_for_answer)
    await send_unified_exam_question(callback.message, state)
    await callback.answer()


async def send_unified_exam_question(message: types.Message, state: FSMContext):
    data = await state.get_data()
    exam_questions = data['exam_questions']
    idx = data['current_index']
    total = len(exam_questions)
    
    if idx < total:
        question = exam_questions[idx]
        await state.update_data(
            correct=question['answer'],
            current_type=question['type']
        )
        
        kb = get_keyboard(question['options'], prefix="unified_exam")
        
        if question['type'] == 'sign':
            question_number = f"🎓 <b>ЕДИНЫЙ ЭКЗАМЕН</b> | Вопрос {idx + 1} из {total} (Знак)\n\n"
        else:
            question_number = f"🎓 <b>ЕДИНЫЙ ЭКЗАМЕН</b> | Вопрос {idx + 1} из {total} (ПДД)\n\n"
        
        await send_question(message, question, kb, question_number=question_number, is_sign=(question['type'] == 'sign'))
    else:
        await finish_unified_exam(message, state)


async def finish_unified_exam(message: types.Message, state: FSMContext):
    data = await state.get_data()
    total = len(data['exam_questions'])
    score = data['score']
    pdd_score = data.get('pdd_score', 0)
    signs_score = data.get('signs_score', 0)
    passed = score >= total * 0.8
    
    if passed:
        result = "🎉 <b>ЕДИНЫЙ ЭКЗАМЕН СДАН!</b>"
    else:
        result = "😔 <b>ЕДИНЫЙ ЭКЗАМЕН НЕ СДАН</b>"
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Попробовать снова", callback_data="unified_exam")],
        [InlineKeyboardButton(text="🏠 В меню", callback_data="menu")]
    ])
    
    await message.answer(
        f"{result}\n\n"
        f"📊 <b>Общий результат:</b> {score} из {total} ({score * 100 // total}%)\n"
        f"📄 <b>ПДД:</b> {pdd_score} из {UNIFIED_PDD_COUNT}\n"
        f"🛑 <b>Знаки:</b> {signs_score} из {UNIFIED_SIGNS_COUNT}",
        reply_markup=kb,
        parse_mode="HTML"
    )
    await state.clear()


@dp.callback_query(UnifiedExamStates.waiting_for_answer, F.data.startswith("unified_exam_"))
async def process_unified_exam_answer(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    correct = data['correct']
    current_type = data['current_type']
    selected = int(callback.data.split("_")[-1])
    
    score = data['score']
    pdd_score = data.get('pdd_score', 0)
    signs_score = data.get('signs_score', 0)
    
    if selected == correct:
        score += 1
        if current_type == 'pdd':
            pdd_score += 1
        else:
            signs_score += 1
    
    await state.update_data(
        score=score,
        pdd_score=pdd_score,
        signs_score=signs_score,
        current_index=data['current_index'] + 1
    )
    
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer()
    await send_unified_exam_question(callback.message, state)


# ============================================
# ЗАПУСК
# ============================================
async def main():
    print("🚀 Запуск бота...")
    try:
        me = await bot.get_me()
        print(f"✅ Бот @{me.username} успешно запущен!")
        print(f"📊 Вопросов ПДД: {len(pdd_questions)}")
        print(f"🛑 Дорожных знаков: {len(signs_questions)}")
        print(f"📝 Экзамен ПДД: {min(PDD_EXAM_COUNT, len(pdd_questions))} вопросов")
        print(f"🛑 Экзамен по знакам: {min(SIGNS_EXAM_COUNT, len(signs_questions))} вопросов")
        print(f"🎓 Единый экзамен: {UNIFIED_PDD_COUNT} ПДД + {UNIFIED_SIGNS_COUNT} знаков")
        print("📱 Откройте Telegram и напишите /start")
        await dp.start_polling(bot)
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    asyncio.run(main())
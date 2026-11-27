"""Хэндлеры пользователя."""
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
)

from system.Bd import oberkared
from system.Bd.oberkared import UserBlockedError
from system.Logger import get_logger

router = Router()
log = get_logger(__name__)


# ==========================================
# FSM-СОСТОЯНИЯ
# ==========================================

class SearchStates(StatesGroup):
    waiting_avito_url = State()


class SubscriptionStates(StatesGroup):
    choosing_payment = State()
    choosing_plan = State()


# ==========================================
# КЛАВИАТУРЫ
# ==========================================

def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Подписка", callback_data="subscription_start")],
        [InlineKeyboardButton(text="🔍 Найти", callback_data="find_start")],
        [InlineKeyboardButton(text="📂 Мои поиски", callback_data="my_searches")],
    ])


def back_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад", callback_data="menu")]
    ])


def bottom_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔍 Мои поиски"), KeyboardButton(text="⭐ Подписки")],
            [KeyboardButton(text="💎 Моя подписка")],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def start_inline_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔍 Мои поиски", callback_data="my_searches"),
            InlineKeyboardButton(text="⭐ Подписки", callback_data="subscription_start"),
        ],
        [
            InlineKeyboardButton(text="💎 Моя подписка", callback_data="inline_my_sub"),
            InlineKeyboardButton(text="👥 Партнерам", callback_data="partners"),
        ],
        [
            InlineKeyboardButton(text="🆘 Помощь", callback_data="help"),
        ],
    ])


def payment_method_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="💎 TON", callback_data="pay_with:ton"),
            InlineKeyboardButton(text="💳 ЮMoney", callback_data="pay_with:yoomoney"),
        ],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="menu")]
    ])


def subscription_plan_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="1 месяц — 400₽ (3 поиска)", callback_data="plan:400")],
        [InlineKeyboardButton(text="3 месяца — 700₽ (5 поисков)", callback_data="plan:700")],
        [InlineKeyboardButton(text="6 месяцев — 1200₽ (Безлимит)", callback_data="plan:1200")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="subscription_start")]
    ])


# ==========================================
# ВСПОМОГАТЕЛЬНОЕ
# ==========================================

async def _safe_edit_or_send(
    message: Message, text: str, kb: InlineKeyboardMarkup,
    parse_mode: str | None = None,
) -> None:
    try:
        await message.edit_text(text, reply_markup=kb, parse_mode=parse_mode)
    except Exception:
        await message.answer(text, reply_markup=kb, parse_mode=parse_mode)


# ==========================================
# БАЗОВЫЕ КОМАНДЫ
# ==========================================

@router.message(F.text == "/start")
async def cmd_start(message: Message, state: FSMContext) -> None:
    """Приветствие. Регистрации НЕТ — /start = случайный прохожий."""
    try:
        await state.clear()
        welcome_text = (
            f"👋 Добро пожаловать, {message.from_user.first_name}!\n\n"
            "🗡 wparser_avito — самый быстрый парсер Avito. Мы доставляем "
            "новые объявления за секунды прямо в Telegram.\n\n"
            "Поддержка: @fostraze"
        )
        await message.answer(welcome_text, reply_markup=start_inline_menu())
        await message.answer(
            "Выберите действие на клавиатуре ниже 👇",
            reply_markup=bottom_keyboard(),
        )
    except Exception:
        log.exception("cmd_start failed")


@router.callback_query(F.data == "menu")
async def cb_menu(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await _safe_edit_or_send(call.message, "Главное меню:", main_menu())
    await call.answer()


# ==========================================
# ПОДПИСКА И ОПЛАТА
# ==========================================

@router.callback_query(F.data == "subscription_start")
async def cb_subscription_start(call: CallbackQuery, state: FSMContext) -> None:
    try:
        await state.set_state(SubscriptionStates.choosing_payment)
        await _safe_edit_or_send(
            call.message,
            "💎 **Оформление подписки**\n\n"
            "Подписка дает доступ к мгновенным уведомлениям о новых объявлениях.\n"
            "Выберите удобный способ оплаты:",
            payment_method_keyboard(),
            parse_mode="Markdown",
        )
    except Exception:
        log.exception("cb_subscription_start failed")
    finally:
        await call.answer()


@router.callback_query(F.data.startswith("pay_with:"), SubscriptionStates.choosing_payment)
async def cb_payment_method(call: CallbackQuery, state: FSMContext) -> None:
    method = call.data.split(":")[1]
    await state.update_data(payment_method=method)
    await state.set_state(SubscriptionStates.choosing_plan)

    method_name = "TON" if method == "ton" else "ЮMoney"
    await _safe_edit_or_send(
        call.message,
        f"💎 Вы выбрали оплату через **{method_name}**.\n\nТеперь выберите срок подписки:",
        subscription_plan_keyboard(),
        parse_mode="Markdown",
    )
    await call.answer()


@router.callback_query(F.data.startswith("plan:"), SubscriptionStates.choosing_plan)
async def cb_plan_choice(call: CallbackQuery, state: FSMContext) -> None:
    plan_amount = int(call.data.split(":")[1])
    state_data = await state.get_data()
    payment_method = state_data.get("payment_method")

    await _safe_edit_or_send(call.message, "⏳ Формируем счет, подождите...", back_menu())
    await call.answer()

    try:
        from logic.Tg.buy.criptopay import create_invoice as create_ton_invoice
        from logic.Tg.buy.qmonney import create_invoice as create_yoomoney_invoice

        if payment_method == "ton":
            invoice_url = await create_ton_invoice(call.from_user.id, plan_amount)
            text = (
                f"✅ Счет на **{plan_amount}₽** (TON) успешно создан!\n\n"
                "Нажмите на кнопку ниже, чтобы перейти к оплате."
            )
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💎 Оплатить TON", url=invoice_url)],
                [InlineKeyboardButton(text="◀️ В главное меню", callback_data="menu")]
            ])
        elif payment_method == "yoomoney":
            invoice_url = await create_yoomoney_invoice(call.from_user.id, plan_amount)
            text = (
                f"✅ Счет на **{plan_amount}₽** (ЮMoney) успешно создан!\n\n"
                "Нажмите на кнопку ниже, чтобы перейти к оплате."
            )
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💳 Оплатить ЮMoney", url=invoice_url)],
                [InlineKeyboardButton(text="◀️ В главное меню", callback_data="menu")]
            ])
        else:
            raise ValueError("Неизвестный способ оплаты")

        await _safe_edit_or_send(call.message, text, kb, parse_mode="Markdown")
    except Exception as e:
        log.exception("Ошибка при создании счета для user %s: %s", call.from_user.id, e)
        await _safe_edit_or_send(
            call.message,
            "❌ Произошла ошибка при создании счета. Попробуйте позже "
            "или обратитесь в поддержку @fostraze.",
            back_menu(),
        )
    finally:
        await state.clear()


# ==========================================
# ПОИСК
# ==========================================

@router.callback_query(F.data == "find_start")
async def cb_find(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SearchStates.waiting_avito_url)
    await _safe_edit_or_send(
        call.message,
        "Отправьте ссылку на результаты поиска Авито (сортировка по дате).\n\n"
        "Например: `https://www.avito.ru/moskva/avtomobili?f=ASgBAgECAkSSA8YQ5geMUgXGEDQ`",
        back_menu(),
        parse_mode="Markdown",
    )
    await call.answer()


@router.message(SearchStates.waiting_avito_url, F.text)
async def handle_link(message: Message, state: FSMContext) -> None:
    """Принимает ссылку, валидирует (в link.save_link) и сохраняет через MVP-путь."""
    raw = (message.text or "").strip()

    if not raw:
        await message.answer(
            "Пустая ссылка. Пришли ссылку вида:\nhttps://www.avito.ru/...",
            reply_markup=back_menu(),
        )
        return

    try:
        search_id = await oberkared.add_search_mvp(
            message.from_user.id,
            raw,
            message.from_user.username,
        )
        await state.clear()
        await message.answer(
            f"✅ Поиск добавлен (ID: {search_id}).\nПарсер скоро начнет проверку.",
            reply_markup=back_menu(),
        )
    except ValueError:
        await message.answer(
            "Это не похоже на ссылку Авито. Пришли ссылку вида:\nhttps://www.avito.ru/...",
            reply_markup=back_menu(),
        )
    except UserBlockedError:
        pass
    except Exception:
        log.exception(
            "Критическая ошибка при сохранении ссылки tg_id=%s",
            message.from_user.id,
        )
        await message.answer(
            "⚠️ Не удалось сохранить ссылку. Попробуйте позже.",
            reply_markup=back_menu(),
        )


# ==========================================
# МОИ ПОИСКИ
# ==========================================

@router.callback_query(F.data == "my_searches")
@router.message(F.text == "🔍 Мои поиски")
async def show_my_searches(event: Message | CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    tg_id = event.from_user.id

    try:
        searches = await oberkared.get_user_searches(tg_id)
        header = "🔍 Мои поиски:\n\n"

        if not searches:
            text = (
                f"{header}У вас пока нет настроенных поисков.\n\n"
                "1️⃣ Откройте Avito и настройте фильтры.\n"
                "2️⃣ Скопируйте ссылку на страницу поиска.\n"
                "3️⃣ Нажмите кнопку «➕ Добавить поиск» ниже!"
            )
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="➕ Добавить поиск", callback_data="find_start")],
                [InlineKeyboardButton(text="⬅️ Главное меню", callback_data="menu")],
            ])
        else:
            kb_rows = [
                [InlineKeyboardButton(
                    text=f"🔗 avito.ru/...{s['url'][-15:]}",
                    callback_data=f"search:{s['id']}",
                )]
                for s in searches
            ]
            kb_rows.append([InlineKeyboardButton(text="➕ Добавить ещё", callback_data="find_start")])
            kb_rows.append([InlineKeyboardButton(text="◀️ Назад", callback_data="menu")])
            kb = InlineKeyboardMarkup(inline_keyboard=kb_rows)
            text = header + "Ваши активные поиски:"

        if isinstance(event, CallbackQuery):
            await _safe_edit_or_send(event.message, text, kb)
            await event.answer()
        else:
            await event.answer(text, reply_markup=kb)

    except Exception:
        log.exception("show_my_searches failed")
        err_text = "⚠️ Ошибка при загрузке поисков."
        if isinstance(event, CallbackQuery):
            await event.answer(err_text, show_alert=True)
        else:
            await event.answer(err_text, reply_markup=back_menu())


@router.callback_query(F.data.startswith("search:"))
async def cb_search_detail(call: CallbackQuery) -> None:
    try:
        search_id = int(call.data.split(":", 1)[1])
        items = await oberkared.get_search_items(search_id, limit=5)

        if not items:
            await _safe_edit_or_send(
                call.message,
                "Парсер ещё ничего не нашёл по этому поиску. "
                "Обычно это занимает 10-20 минут.",
                back_menu(),
            )
            await call.answer()
            return

        text = "📌 **Последние найденные объявления:**\n\n" + "\n\n".join(
            f"• {it['title']}\n💰 {it['price']} ₽\n🔗 {it['url']}" for it in items
        )
        await _safe_edit_or_send(call.message, text, back_menu(), parse_mode="Markdown")
        await call.answer()
    except Exception:
        log.exception("cb_search_detail failed")
        await call.answer("⚠️ Ошибка", show_alert=True)


# ==========================================
# КНОПКИ МЕНЮ
# ==========================================

@router.message(F.text == "⭐ Подписки")
async def btn_subscriptions(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "💎 Управление подпиской\n\nВыберите действие:",
        reply_markup=start_inline_menu(),
    )


@router.message(F.text == "💎 Моя подписка")
@router.callback_query(F.data == "inline_my_sub")
async def cb_my_sub(event: Message | CallbackQuery, state: FSMContext) -> None:
    if isinstance(event, CallbackQuery):
        await state.clear()
    text = "📊 Для просмотра статуса подписки нажмите «Оформить/Продлить»."
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💎 Оформить подписку", callback_data="subscription_start")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="menu")]
    ])
    if isinstance(event, CallbackQuery):
        await _safe_edit_or_send(event.message, text, kb)
        await event.answer()
    else:
        await event.answer(text, reply_markup=kb)


@router.callback_query(F.data.in_({"partners", "help"}))
async def cb_info(call: CallbackQuery) -> None:
    text = (
        "🤝 Информация для партнеров: по вопросам сотрудничества — @fostraze"
        if call.data == "partners"
        else "🆘 Раздел помощи.\nПоддержка: @fostraze"
    )
    await _safe_edit_or_send(call.message, text, back_menu())
    await call.answer()
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot.keyboards.inline import cancel_kb, main_menu
from bot.services.vk_music import vk_authenticate
from bot.storage.db import save_vk_token

router = Router()


class VKAuth(StatesGroup):
    waiting_login = State()
    waiting_password = State()


@router.callback_query(F.data == "auth_vk")
async def start_vk_auth(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.message.answer(
        "Введи свой логин ВКонтакте (телефон или email):",
        reply_markup=cancel_kb(),
    )
    await state.set_state(VKAuth.waiting_login)
    await callback.answer()


@router.message(VKAuth.waiting_login)
async def process_vk_login(message: Message, state: FSMContext) -> None:
    await state.update_data(login=message.text.strip())
    await message.answer("Теперь введи пароль:", reply_markup=cancel_kb())
    await state.set_state(VKAuth.waiting_password)
    # Delete the login message for security
    try:
        await message.delete()
    except Exception:
        pass


@router.message(VKAuth.waiting_password)
async def process_vk_password(message: Message, state: FSMContext) -> None:
    # Delete the password message immediately
    try:
        await message.delete()
    except Exception:
        pass

    data = await state.get_data()
    login = data["login"]
    password = message.text.strip()

    status_msg = await message.answer("Авторизуюсь в VK...")

    try:
        token = await vk_authenticate(login, password)
        await save_vk_token(message.from_user.id, token)
        await status_msg.edit_text(
            "VK подключён! Теперь подключи Яндекс Музыку.",
            reply_markup=main_menu(),
        )
    except Exception as e:
        error_text = str(e)
        if "captcha" in error_text.lower():
            hint = "VK запросил капчу. Попробуй позже или используй другую сеть."
        elif "2fa" in error_text.lower() or "code" in error_text.lower():
            hint = "Аккаунт с двухфакторной аутентификацией. Отключи 2FA временно или создай пароль приложения в настройках VK."
        else:
            hint = f"Ошибка авторизации: {error_text}"
        await status_msg.edit_text(hint, reply_markup=main_menu())
    finally:
        await state.clear()

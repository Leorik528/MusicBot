from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot.keyboards.inline import cancel_kb, main_menu
from bot.services.yandex_music_service import init_yandex_client
from bot.storage.db import save_yandex_token

router = Router()

YANDEX_OAUTH_INSTRUCTIONS = (
    "Для авторизации в Яндекс Музыке:\n\n"
    "1. Перейди по ссылке: https://oauth.yandex.ru/authorize?response_type=token"
    "&client_id=23cabbbdc6cd418abb4b39c32c41195d\n"
    "2. Авторизуйся в Яндексе\n"
    "3. Скопируй токен из адресной строки (после access_token=)\n"
    "4. Отправь токен мне сюда\n\n"
    "Токен выглядит как длинная строка из букв и цифр."
)


class YandexAuth(StatesGroup):
    waiting_token = State()


@router.callback_query(F.data == "auth_yandex")
async def start_yandex_auth(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.message.answer(
        YANDEX_OAUTH_INSTRUCTIONS,
        reply_markup=cancel_kb(),
        disable_web_page_preview=True,
    )
    await state.set_state(YandexAuth.waiting_token)
    await callback.answer()


@router.message(YandexAuth.waiting_token)
async def process_yandex_token(message: Message, state: FSMContext) -> None:
    token = message.text.strip()

    # Delete the token message for security
    try:
        await message.delete()
    except Exception:
        pass

    status_msg = await message.answer("Проверяю токен Яндекс Музыки...")

    try:
        client = await init_yandex_client(token)
        name = client.me.account.display_name or client.me.account.login
        await save_yandex_token(message.from_user.id, token)
        await status_msg.edit_text(
            f"Яндекс Музыка подключена! Аккаунт: {name}",
            reply_markup=main_menu(),
        )
    except Exception as e:
        await status_msg.edit_text(
            f"Не удалось авторизоваться: {e}\nПопробуй получить токен заново.",
            reply_markup=main_menu(),
        )
    finally:
        await state.clear()

from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from bot.keyboards.inline import main_menu
from bot.storage.db import get_tokens

router = Router()

WELCOME = (
    "Привет! Я помогу перенести твою музыку из ВКонтакте в Яндекс Музыку.\n\n"
    "Шаги:\n"
    "1. Авторизуйся в VK\n"
    "2. Авторизуйся в Яндекс Музыке\n"
    "3. Нажми «Начать перенос»\n\n"
    "Выбери действие:"
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(WELCOME, reply_markup=main_menu())


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "/start — главное меню\n"
        "/status — проверить подключения\n"
        "/reset — сбросить все данные"
    )


@router.message(Command("status"))
async def cmd_status(message: Message) -> None:
    vk_token, ya_token = await get_tokens(message.from_user.id)
    vk_status = "подключён" if vk_token else "не подключён"
    ya_status = "подключён" if ya_token else "не подключён"
    await message.answer(
        f"VK: {vk_status}\n"
        f"Яндекс Музыка: {ya_status}"
    )

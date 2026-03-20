from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="1. Войти в VK", callback_data="auth_vk")],
        [InlineKeyboardButton(text="2. Войти в Яндекс Музыку", callback_data="auth_yandex")],
        [InlineKeyboardButton(text="3. Начать перенос", callback_data="start_transfer")],
        [InlineKeyboardButton(text="Статус подключений", callback_data="status")],
    ])


def cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Отмена", callback_data="cancel")],
    ])


def confirm_transfer_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Да, начать перенос", callback_data="confirm_transfer")],
        [InlineKeyboardButton(text="Отмена", callback_data="cancel")],
    ])

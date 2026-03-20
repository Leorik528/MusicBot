from aiogram import Router, F
from aiogram.types import CallbackQuery, Message

from bot.keyboards.inline import confirm_transfer_kb, main_menu
from bot.services.transfer import TransferProgress, transfer_all
from bot.services.vk_music import get_vk_user_id
from bot.services.yandex_music_service import init_yandex_client
from bot.storage.db import get_tokens, clear_user

router = Router()


@router.callback_query(F.data == "status")
async def show_status(callback: CallbackQuery) -> None:
    vk_token, ya_token = await get_tokens(callback.from_user.id)
    vk_status = "подключён" if vk_token else "не подключён"
    ya_status = "подключён" if ya_token else "не подключён"
    await callback.message.answer(
        f"VK: {vk_status}\nЯндекс Музыка: {ya_status}",
        reply_markup=main_menu(),
    )
    await callback.answer()


@router.callback_query(F.data == "cancel")
async def cancel_action(callback: CallbackQuery) -> None:
    await callback.message.answer("Действие отменено.", reply_markup=main_menu())
    await callback.answer()


@router.callback_query(F.data == "start_transfer")
async def start_transfer(callback: CallbackQuery) -> None:
    vk_token, ya_token = await get_tokens(callback.from_user.id)
    if not vk_token:
        await callback.message.answer(
            "Сначала подключи VK!", reply_markup=main_menu()
        )
        await callback.answer()
        return
    if not ya_token:
        await callback.message.answer(
            "Сначала подключи Яндекс Музыку!", reply_markup=main_menu()
        )
        await callback.answer()
        return

    await callback.message.answer(
        "Будут перенесены все треки и плейлисты из VK в Яндекс Музыку.\n"
        "Это может занять некоторое время. Продолжить?",
        reply_markup=confirm_transfer_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "confirm_transfer")
async def confirm_transfer(callback: CallbackQuery) -> None:
    vk_token, ya_token = await get_tokens(callback.from_user.id)
    if not vk_token or not ya_token:
        await callback.message.answer(
            "Токены не найдены. Подключи оба сервиса заново.",
            reply_markup=main_menu(),
        )
        await callback.answer()
        return

    await callback.answer()
    status_msg = await callback.message.answer("Подготовка к переносу...")

    try:
        vk_user_id = await get_vk_user_id(vk_token)
        yandex_client = await init_yandex_client(ya_token)
    except Exception as e:
        await status_msg.edit_text(
            f"Ошибка подключения: {e}", reply_markup=main_menu()
        )
        return

    progress = TransferProgress()

    try:
        async for p in transfer_all(vk_token, vk_user_id, yandex_client, progress):
            stage_label = (
                "Треки → Мне нравится"
                if p.stage == "tracks"
                else f"Плейлист: {p.stage.removeprefix('playlist:')}"
            )
            text = (
                f"<b>{stage_label}</b>\n"
                f"Обработано: {p.processed}/{p.total}\n"
                f"Найдено: {p.found} | Не найдено: {p.not_found}\n"
                f"Текущий: {p.current_track}"
            )
            try:
                await status_msg.edit_text(text, parse_mode="HTML")
            except Exception:
                pass  # Telegram may reject identical edits

        # Final report
        not_found_report = ""
        if progress.not_found_list:
            sample = progress.not_found_list[:20]
            not_found_report = "\n\nНе найдены:\n" + "\n".join(
                f"• {t}" for t in sample
            )
            if len(progress.not_found_list) > 20:
                not_found_report += (
                    f"\n...и ещё {len(progress.not_found_list) - 20} треков"
                )

        await status_msg.edit_text(
            f"Перенос завершён!{not_found_report}",
            reply_markup=main_menu(),
        )
    except Exception as e:
        await status_msg.edit_text(
            f"Ошибка во время переноса: {e}", reply_markup=main_menu()
        )

import aiosqlite
from bot.config import DB_PATH


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                telegram_id INTEGER PRIMARY KEY,
                vk_token TEXT,
                yandex_token TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()


async def save_vk_token(telegram_id: int, token: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO users (telegram_id, vk_token)
               VALUES (?, ?)
               ON CONFLICT(telegram_id) DO UPDATE SET vk_token = ?""",
            (telegram_id, token, token),
        )
        await db.commit()


async def save_yandex_token(telegram_id: int, token: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO users (telegram_id, yandex_token)
               VALUES (?, ?)
               ON CONFLICT(telegram_id) DO UPDATE SET yandex_token = ?""",
            (telegram_id, token, token),
        )
        await db.commit()


async def get_tokens(telegram_id: int) -> tuple[str | None, str | None]:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT vk_token, yandex_token FROM users WHERE telegram_id = ?",
            (telegram_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None, None
        return row[0], row[1]


async def clear_user(telegram_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM users WHERE telegram_id = ?", (telegram_id,))
        await db.commit()

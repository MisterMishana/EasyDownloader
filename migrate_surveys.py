"""
Скрипт для миграции таблицы surveys.
Удаляет старую таблицу и пересоздаёт её с новыми полями (q4, q5, q6).

ВАЖНО: Все существующие данные опросов будут удалены!
"""
import asyncio
import aiosqlite


async def migrate_surveys_table():
    db_path = "./bot.db"

    async with aiosqlite.connect(db_path) as conn:
        cursor = await conn.cursor()

        # Проверяем, существует ли таблица
        await cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='surveys';"
        )
        exists = await cursor.fetchone()

        if exists:
            print("🗑️  Удаляю старую таблицу surveys...")
            await cursor.execute("DROP TABLE surveys;")
            await conn.commit()
            print("✅ Таблица surveys удалена.")
        else:
            print("ℹ️  Таблица surveys не найдена.")

        # Пересоздаём таблицу с новыми полями
        print("🔨 Создаю новую таблицу surveys...")
        await cursor.execute("""
            CREATE TABLE surveys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                q1 VARCHAR NOT NULL,
                q2 VARCHAR NOT NULL,
                q3 VARCHAR NOT NULL,
                q4 VARCHAR NOT NULL,
                q5 VARCHAR NOT NULL,
                q6 VARCHAR,
                created_at DATETIME DEFAULT (CURRENT_TIMESTAMP),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
        """)
        await cursor.execute(
            "CREATE INDEX ix_surveys_user_id ON surveys (user_id);"
        )
        await conn.commit()
        print("✅ Таблица surveys успешно пересоздана!")


if __name__ == "__main__":
    asyncio.run(migrate_surveys_table())

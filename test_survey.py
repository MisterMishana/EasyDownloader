"""
Тестовый скрипт для проверки работы опроса
"""
import asyncio
import aiosqlite
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select, func

async def test_survey():
    DATABASE_URL = "sqlite+aiosqlite:///./bot.db"
    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session_maker() as session:
        # Проверяем пользователей
        from database.models.user_model import UserModel
        from database.models.survey_model import SurveyModel
        
        result = await session.execute(select(UserModel))
        users = result.scalars().all()
        print(f"Users in DB: {len(users)}")
        for u in users:
            print(f"  - id={u.id}, telegram_id={u.telegram_id}, username={u.username}")
        
        # Проверяем опросы
        result = await session.execute(select(SurveyModel))
        surveys = result.scalars().all()
        print(f"\nSurveys in DB: {len(surveys)}")
        for s in surveys:
            print(f"  - id={s.id}, user_id={s.user_id}, q1={s.q1}")
        
        # Проверяем Foreign Key constraints
        async with aiosqlite.connect('./bot.db') as conn:
            cursor = await conn.cursor()
            await cursor.execute("PRAGMA foreign_keys;")
            fk_status = await cursor.fetchone()
            print(f"\nForeign keys enabled: {fk_status[0] if fk_status else 'NO'}")
            
            # Проверяем целостность данных
            await cursor.execute("""
                SELECT s.id, s.user_id 
                FROM surveys s 
                LEFT JOIN users u ON s.user_id = u.id 
                WHERE u.id IS NULL
            """)
            orphaned = await cursor.fetchall()
            if orphaned:
                print(f"\n⚠️  Found {len(orphaned)} orphaned surveys:")
                for o in orphaned:
                    print(f"  - survey id={o[0]}, user_id={o[1]}")
            else:
                print("\n✅ All surveys have valid user references")

asyncio.run(test_survey())

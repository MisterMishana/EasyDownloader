import asyncio
import aiosqlite

async def check():
    async with aiosqlite.connect('./bot.db') as conn:
        cursor = await conn.cursor()
        await cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = await cursor.fetchall()
        print('Tables:', tables)
        
        if ('surveys',) in tables:
            await cursor.execute('PRAGMA table_info(surveys);')
            cols = await cursor.fetchall()
            print('\nSurveys columns:')
            for col in cols:
                print(f'  {col}')
            
            await cursor.execute('SELECT COUNT(*) FROM surveys;')
            count = await cursor.fetchone()
            print(f'\nSurveys count: {count[0]}')
        
        if ('users',) in tables:
            await cursor.execute('PRAGMA table_info(users);')
            cols = await cursor.fetchall()
            print('\nUsers columns:')
            for col in cols:
                print(f'  {col}')
            
            await cursor.execute('SELECT COUNT(*) FROM users;')
            count = await cursor.fetchone()
            print(f'\nUsers count: {count[0]}')

asyncio.run(check())

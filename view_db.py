import asyncio
import aiosqlite
import os

async def check_db():
    # Абсолютный путь к базе данных
    DB_PATH = os.path.join(os.path.dirname(__file__), "easydownloader.db")
    print(f"Database path: {DB_PATH}")
    print(f"File exists: {os.path.exists(DB_PATH)}\n")
    
    async with aiosqlite.connect(DB_PATH) as conn:
        cursor = await conn.cursor()
        
        # Получаем список всех таблиц
        await cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = await cursor.fetchall()
        print('=== TABLES ===')
        for table in tables:
            print(f'  - {table[0]}')
        
        # Для каждой таблицы выводим структуру
        for table in tables:
            table_name = table[0]
            print(f'\n=== {table_name.upper()} ===')
            
            # Столбцы
            await cursor.execute(f'PRAGMA table_info({table_name});')
            cols = await cursor.fetchall()
            print('Columns:')
            for col in cols:
                cid, name, col_type, notnull, default, pk = col
                pk_marker = " [PK]" if pk else ""
                null_marker = " NOT NULL" if notnull else ""
                print(f'  - {name}: {col_type}{pk_marker}{null_marker}')
            
            # Foreign keys
            await cursor.execute(f'PRAGMA foreign_key_list({table_name});')
            fks = await cursor.fetchall()
            if fks:
                print('Foreign Keys:')
                for fk in fks:
                    print(f'  - {fk[3]} -> {fk[2]}({fk[4]})')
            
            # Индексы
            await cursor.execute(f'PRAGMA index_list({table_name});')
            indexes = await cursor.fetchall()
            if indexes:
                print('Indexes:')
                for idx in indexes:
                    print(f'  - {idx[1]} (unique: {bool(idx[2])})')
            
            # Количество записей
            await cursor.execute(f'SELECT COUNT(*) FROM {table_name};')
            count = await cursor.fetchone()
            print(f'Record count: {count[0]}')

asyncio.run(check_db())

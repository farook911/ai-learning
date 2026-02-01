
import asyncio
import os
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
import dotenv

dotenv.load_dotenv()

DATABASE_URL = "postgresql+asyncpg://user:password@localhost:5433/lms_db"

async def migrate():
    engine = create_async_engine(DATABASE_URL)
    async with engine.begin() as conn:
        try:
            print("Attempting to add transcript column...")
            # For PostgreSQL
            await conn.execute(text("ALTER TABLE course_progress ADD COLUMN transcript JSON DEFAULT '[]';"))
            print("Column added successfully.")
        except Exception as e:
            print(f"Migration failed (maybe column exists?): {e}")

if __name__ == "__main__":
    asyncio.run(migrate())

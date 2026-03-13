import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings

settings = get_settings()

# Ensure data directory exists for SQLite
db_url = settings.DATABASE_URL
if "sqlite" in db_url:
    # Extract path from URL like sqlite+aiosqlite:///./data/auroravision.db
    db_path = db_url.split("///")[-1]
    db_dir = os.path.dirname(db_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # ── 自动迁移：为已有表补充新增列（SQLite 不支持 ALTER COLUMN，只能 ADD） ──
    _migrations = [
        ("tasks", "scene_type", "VARCHAR(30) DEFAULT 'main_image'"),
        ("tasks", "extra_config", "TEXT DEFAULT '{}'"),
    ]
    async with engine.begin() as conn:
        for table, column, col_type in _migrations:
            try:
                from sqlalchemy import text
                await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}"))
                import logging
                logging.getLogger("database").info(f"[MIGRATION] Added column {table}.{column}")
            except Exception:
                pass  # Column already exists, skip

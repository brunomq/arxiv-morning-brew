from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from arxiv_morning_brew.config import settings
from arxiv_morning_brew.db.base import Base

engine = create_async_engine(settings.database_url, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def create_tables() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

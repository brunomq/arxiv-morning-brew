import pathlib
import sys

# Make sure tests always exercise THIS checkout's src/, even if another
# copy of the package happens to be installed in the environment.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

import arxiv_morning_brew.db.models  # noqa: F401  (register all tables)
from arxiv_morning_brew.db.base import Base


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    await engine.dispose()

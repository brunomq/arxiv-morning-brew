from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from arxiv_morning_brew.db.models import User


async def seed_database(session: AsyncSession) -> None:
    result = await session.execute(select(User).where(User.id == 1))
    if result.scalar_one_or_none() is None:
        session.add(User(id=1, email="default@example.com", is_admin=False))

    result = await session.execute(select(User).where(User.is_admin == True))  # noqa: E712
    if result.scalar_one_or_none() is None:
        session.add(User(email="admin@example.com", is_admin=True))

    await session.commit()

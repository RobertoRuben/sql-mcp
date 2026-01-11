from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from ..db import AsyncSessionLocal


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Provides an asynchronous database session with automatic lifecycle management.

    This function is designed to be used as a dependency injection provider.
    It creates a new `AsyncSession` using a context manager, ensuring that the
    session is properly closed (returned to the connection pool) after the
    consuming function finishes execution, even if an exception occurs.

    Yields:
        AsyncSession: An active, asynchronous SQLAlchemy session bound to the
            configured database engine.
    """
    async with AsyncSessionLocal() as session:
        yield session
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from src.app.database import get_async_session
from src.app.services import SQLServiceImpl, ISqlService

@asynccontextmanager
async def get_sql_service() -> AsyncGenerator[ISqlService, None]:
    """
    Provides an ISqlService instance as an async context manager.

    This decorator allows the usage of 'async with' in the tools.
    It manages the session lifecycle, ensuring the session is closed
    automatically when the 'with' block exits.
    """
    
    async for session in get_async_session():
        service = SQLServiceImpl(session)
        yield service
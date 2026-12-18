import asyncio
from functools import lru_cache
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.ext.asyncio import create_async_engine


class Settings(BaseSettings):                  # reads ORDERS_DATABASE_URL etc. from the environment
    model_config = SettingsConfigDict(env_prefix="ORDERS_")
    database_url: str = "postgresql+asyncpg://orders:secret@localhost/orders"
    pool_size: int = 5


@lru_cache
def get_settings() -> Settings:
    print("reading settings")                  # proves it runs once per process
    return Settings()


app = FastAPI()


@app.get("/config")
async def config(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, int]:
    return {"pool_size": settings.pool_size}


async def main() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for _ in range(3):
            print((await client.get("/config")).json())

    s = get_settings()
    engine = create_async_engine(s.database_url, pool_size=s.pool_size, max_overflow=10, pool_pre_ping=True)
    print(engine.dialect.driver, engine.pool.status())          # nothing connected yet: connections open lazily
    psycopg_engine = create_async_engine(s.database_url.replace("+asyncpg", "+psycopg"))
    print(psycopg_engine.dialect.driver)
    await engine.dispose()
    await psycopg_engine.dispose()


asyncio.run(main())

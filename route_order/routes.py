import asyncio

import httpx
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


@app.get("/orders/{order_id}")
async def get_order(order_id: int) -> dict[str, int]:
    return {"order_id": order_id}


@app.get("/orders/recent")                       # declared too late -> never reached
async def recent_orders(limit: int = 5) -> dict[str, int]:
    return {"recent": limit}


@app.get("/orders")
async def list_orders(status: str | None = None, limit: int = 20) -> dict[str, str | int | None]:
    return {"status": status, "limit": limit}


class Note(BaseModel):
    text: str


@app.post("/orders/{order_id}/notes", status_code=201)
async def add_note(order_id: int, note: Note, urgent: bool = False) -> dict[str, str | int | bool]:
    return {"order_id": order_id, "text": note.text, "urgent": urgent}     # path + body + query


async def main() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for r in [
            await client.get("/orders/42"),
            await client.get("/orders/recent"),
            await client.get("/orders", params={"status": "paid"}),
            await client.get("/orders", params={"limit": "lots"}),
            await client.post("/orders/42/notes", params={"urgent": "true"}, json={"text": "gift wrap"}),
        ]:
            print(r.status_code, r.json() if r.status_code < 400 else [e["loc"] for e in r.json()["detail"]])


asyncio.run(main())

import asyncio
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException


def require_api_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    if x_api_key != "expected-key":
        raise HTTPException(status_code=401, detail="Invalid API key")


router = APIRouter(prefix="/orders", tags=["orders"], dependencies=[Depends(require_api_key)])


@router.get("/{order_id}")
async def get_order(order_id: int) -> dict[str, int]:
    return {"order_id": order_id}


@router.post("/{order_id}/refund")             # new route: protected without remembering anything
async def refund(order_id: int) -> dict[str, str]:
    return {"refunded": str(order_id)}


app = FastAPI()
app.include_router(router)


@app.get("/health")                            # outside the router: public on purpose
async def health() -> dict[str, str]:
    return {"status": "ok"}


async def main() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        key = {"x-api-key": "expected-key"}
        for r in [
            await client.get("/orders/42"),
            await client.post("/orders/42/refund"),
            await client.get("/orders/42", headers=key),
            await client.get("/health"),
        ]:
            print(r.status_code, r.json())


asyncio.run(main())

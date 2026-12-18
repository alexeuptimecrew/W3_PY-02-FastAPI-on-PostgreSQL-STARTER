import asyncio
import time

import httpx
from fastapi import FastAPI

app = FastAPI()


def fetch_price_blocking(sku: str) -> str:     # stand-in for requests.get or a sync SDK
    time.sleep(1)
    return "9.50"


@app.get("/prices/{sku}")
async def price(sku: str) -> dict[str, str]:
    # TODO: this freezes EVERY request while it waits -> fix it so two calls overlap
    return {"sku": sku, "price": fetch_price_blocking(sku)}


async def main() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        start = time.perf_counter()
        a, b = await asyncio.gather(client.get("/prices/A-100"), client.get("/prices/B-200"))
        print(a.json(), b.json())
        print(f"two requests took {time.perf_counter() - start:.1f}s")      # expect: 1.0s


asyncio.run(main())

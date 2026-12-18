import asyncio

import httpx
from starlette.types import Receive, Scope, Send


async def app(scope: Scope, receive: Receive, send: Send) -> None:     # the whole ASGI contract
    if scope["type"] != "http":
        return
    print(f"scope: {scope['method']} {scope['path']}")
    await send({"type": "http.response.start", "status": 200,
                "headers": [(b"content-type", b"text/plain")]})
    await send({"type": "http.response.body", "body": b"order 42"})


async def main() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/orders/42")
        print(r.status_code, r.headers["content-type"], r.text)


if __name__ == "__main__":
    asyncio.run(main())

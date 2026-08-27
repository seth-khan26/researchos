import asyncio
import json

import redis.asyncio as aioredis
from fastapi import APIRouter, Request
from sse_starlette.sse import EventSourceResponse

from app.core.redis_client import get_redis

router = APIRouter(prefix="/api/research", tags=["stream"])


@router.get("/{research_id}/stream")
async def stream_research(research_id: str, request: Request):
    async def event_generator():
        r = await get_redis()
        pubsub = r.pubsub()
        await pubsub.subscribe(f"research:{research_id}")

        try:
            while True:
                if await request.is_disconnected():
                    break

                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if message and message["type"] == "message":
                    yield {"data": message["data"], "event": "message"}
                else:
                    yield {"data": json.dumps({"type": "heartbeat"}), "event": "heartbeat"}
                    await asyncio.sleep(2)
        finally:
            await pubsub.unsubscribe(f"research:{research_id}")
            await pubsub.aclose()

    return EventSourceResponse(event_generator())

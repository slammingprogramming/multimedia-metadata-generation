from __future__ import annotations

import asyncio


class EventBus:
    def __init__(self) -> None:
        self.subscribers: set[asyncio.Queue[dict[str, object]]] = set()

    async def publish(self, payload: dict[str, object]) -> None:
        for queue in list(self.subscribers):
            await queue.put(payload)

    def subscribe(self) -> asyncio.Queue[dict[str, object]]:
        queue: asyncio.Queue[dict[str, object]] = asyncio.Queue()
        self.subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[dict[str, object]]) -> None:
        self.subscribers.discard(queue)


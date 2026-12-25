"""Limits on request size and on how often one client may send reports."""

import threading
import time
from collections import deque
from collections.abc import Callable

from starlette.responses import JSONResponse

MAX_BODY_BYTES = 16 * 1024


class RateLimiter:
    """Allows a number of events in a sliding time window, per client and from all clients.

    The total also holds when someone sends a different made-up address with every request.

    Kept in memory only, so client addresses are never stored. Each server process counts
    separately.
    """

    def __init__(
        self,
        events: int,
        seconds: float,
        total: int,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._events = events
        self._total = total
        self._all: deque[float] = deque()
        self._seconds = seconds
        self._clock = clock
        self._seen: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, client: str) -> bool:
        now = self._clock()
        with self._lock:
            for key in [k for k, times in self._seen.items() if times[-1] <= now - self._seconds]:
                del self._seen[key]
            times = self._seen.get(client, deque())
            while times and times[0] <= now - self._seconds:
                times.popleft()
            while self._all and self._all[0] <= now - self._seconds:
                self._all.popleft()
            if len(times) >= self._events or len(self._all) >= self._total:
                return False
            times.append(now)
            self._seen[client] = times  # refused clients are not remembered
            self._all.append(now)
            return True


class BodyLimit:
    """Refuses request bodies over the limit, including ones sent without a length."""

    def __init__(self, app, max_bytes: int = MAX_BODY_BYTES):
        self._app = app
        self._max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        messages, size = [], 0
        while True:
            message = await receive()
            messages.append(message)
            size += len(message.get("body", b""))
            if size > self._max_bytes:
                response = JSONResponse({"detail": "The request is too large"}, 413)
                await response(scope, receive, send)
                return
            if message["type"] != "http.request" or not message.get("more_body"):
                break

        async def replay():
            return messages.pop(0) if messages else await receive()

        await self._app(scope, replay, send)

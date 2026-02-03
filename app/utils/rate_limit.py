from __future__ import annotations

import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self) -> None:
        self._store: dict[tuple[int, str], deque[float]] = defaultdict(deque)

    def allow(self, user_id: int, key: str, max_calls: int, per_seconds: int) -> bool:
        now = time.time()
        bucket = self._store[(user_id, key)]
        while bucket and now - bucket[0] > per_seconds:
            bucket.popleft()
        if len(bucket) >= max_calls:
            return False
        bucket.append(now)
        return True

"""Redis-backed cache with transparent in-memory LRU fallback for embeddings and frequent queries."""

from __future__ import annotations

import hashlib
import json
import os
import time
from collections import OrderedDict
from typing import Any


class CacheStore:
    """Hybrid cache: uses Redis if REDIS_URL is reachable, otherwise bounded in-memory TTL LRU."""

    def __init__(self, redis_url: str | None = None, max_memory_items: int = 512, default_ttl: int = 3600) -> None:
        self.default_ttl = default_ttl
        self.max_memory_items = max_memory_items
        self._memory: OrderedDict[str, tuple[float, str]] = OrderedDict()
        self._redis = None
        url = redis_url or os.getenv("REDIS_URL", "")
        if url:
            try:
                import redis

                client = redis.Redis.from_url(url, socket_connect_timeout=1.0, socket_timeout=1.0, decode_responses=True)
                client.ping()
                self._redis = client
            except Exception:
                self._redis = None

    @property
    def backend(self) -> str:
        return "redis" if self._redis is not None else "memory"

    @staticmethod
    def make_key(namespace: str, payload: Any) -> str:
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
        return f"nyayaai:{namespace}:{digest}"

    def get_json(self, key: str) -> Any | None:
        if self._redis is not None:
            try:
                val = self._redis.get(key)
                return json.loads(val) if val is not None else None
            except Exception:
                pass
        item = self._memory.get(key)
        if item is None:
            return None
        expires_at, raw = item
        if time.time() > expires_at:
            self._memory.pop(key, None)
            return None
        self._memory.move_to_end(key)
        return json.loads(raw)

    def set_json(self, key: str, value: Any, ttl: int | None = None) -> None:
        ttl_s = ttl if ttl is not None else self.default_ttl
        raw = json.dumps(value, ensure_ascii=False, default=str)
        if self._redis is not None:
            try:
                self._redis.setex(key, ttl_s, raw)
                return
            except Exception:
                pass
        self._memory[key] = (time.time() + ttl_s, raw)
        self._memory.move_to_end(key)
        while len(self._memory) > self.max_memory_items:
            self._memory.popitem(last=False)

    def clear(self) -> None:
        self._memory.clear()

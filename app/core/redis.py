import json
import logging
from typing import Optional, Any
import redis.asyncio as aioredis
from app.core.config import settings

logger = logging.getLogger("redis_manager")

class MemoryCacheFallback:
    """In-memory cache fallback used if Redis server is disabled or unavailable."""
    def __init__(self):
        self._store = {}

    async def get(self, key: str) -> Optional[str]:
        return self._store.get(key)

    async def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        self._store[key] = value
        return True

    async def delete(self, key: str) -> bool:
        self._store.pop(key, None)
        return True

    async def flushdb(self) -> bool:
        self._store.clear()
        return True

    async def ping(self) -> bool:
        return True

class RedisManager:
    """Redis manager handling async connections, JSON caching, and token blacklisting."""
    def __init__(self):
        self.client = None

    async def connect(self):
        if settings.REDIS_ENABLED:
            try:
                self.client = aioredis.from_url(
                    settings.REDIS_URL,
                    encoding="utf-8",
                    decode_responses=True
                )
                await self.client.ping()
                logger.info("Successfully connected to Redis instance.")
            except Exception as e:
                logger.warning(f"Failed to connect to Redis ({e}). Falling back to In-Memory Cache.")
                self.client = MemoryCacheFallback()
        else:
            logger.info("REDIS_ENABLED is False. Using In-Memory Cache Fallback.")
            self.client = MemoryCacheFallback()

    async def disconnect(self):
        if self.client and hasattr(self.client, "close"):
            await self.client.close()

    async def get_json(self, key: str) -> Optional[Any]:
        """Retrieves and deserializes JSON from cache."""
        if not self.client:
            return None
        try:
            val = await self.client.get(key)
            if val:
                return json.loads(val)
        except Exception as e:
            logger.error(f"Redis GET Error: {e}")
        return None

    async def set_json(self, key: str, value: Any, expire_seconds: int = 300) -> bool:
        """Serializes and caches value as JSON with expiration."""
        if not self.client:
            return False
        try:
            val_str = json.dumps(value)
            await self.client.set(key, val_str, ex=expire_seconds)
            return True
        except Exception as e:
            logger.error(f"Redis SET Error: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Removes key from cache."""
        if not self.client:
            return False
        try:
            await self.client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Redis DELETE Error: {e}")
            return False

    async def is_token_blacklisted(self, token: str) -> bool:
        """Checks if a JWT token has been revoked / logged out."""
        if not self.client:
            return False
        key = f"blacklist:{token}"
        val = await self.client.get(key)
        return val is not None

    async def blacklist_token(self, token: str, expire_seconds: int = 3600):
        """Blacklists a revoked JWT token until it naturally expires."""
        if not self.client:
            return
        key = f"blacklist:{token}"
        await self.client.set(key, "revoked", ex=expire_seconds)

redis_client = RedisManager()

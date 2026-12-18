"""
Модуль управления кэшированием результатов LLM
"""

import os
import json
import hashlib


from typing import TypeVar

from pydantic import BaseModel, ValidationError
from redis.exceptions import RedisError 

from infrastructure.redis_client import RedisClient

T = TypeVar("T", bound=BaseModel)


class CacheManager:

    def __init__(self):
        self.redis = RedisClient()

        self.enabled = os.getenv(
            "CACHE_ENABLED", "true"
        ).strip().lower() == "true"

        self.ttl = int(os.getenv("CACHE_TTL", "86400"))

        self.prefix = "ai_tutor:cache"

    def generate_key(self, namespace:str, data:dict) -> str:

        """Метод формирует ключ кеширования на основе, переданных данных"""

        serialized_data = json.dumps(
            data,
            sort_keys=True,
            ensure_ascii=False
        )

        hash_value = hashlib.sha256(
            serialized_data.encode("utf-8")
        ).hexdigest()

        return f"{self.prefix}:{namespace}:{hash_value}"

    def get(self, key: str, schema: type[T]) -> T | None:

        """
        Метод получения результата из Redis
        """

        if not self.enabled:
            return None

        try:
            cached_data = self.redis.client.get(key)

            if cached_data is None:
                print("[Redis] Cache MISS")

                return None

            result = schema.model_validate_json(cached_data)

            print("[Redis] Cache HIT")

            return result

        except ValidationError:
            print("[Redis] Некорректная структура кеша")

            self.delete(key)

            return None

        except RedisError as error:
            print(f"[Redis] Ошибка чтения: {error}")

            return None


    def set(self, key: str, value: BaseModel, ttl: int | None = None) -> bool:

        """
        Метод сохранения Pydantic-объект в Redis
        """

        if not self.enabled:
            return False

        try:

            serialized_data = value.model_dump_json()

            self.redis.client.set(
                name=key,
                value=serialized_data,
                ex=ttl if ttl is not None else self.ttl
            )

            print("[Redis] Результат сохранён")

            return True

        except RedisError as error:
            print(f"[Redis] Ошибка записи: {error}")

            return False

    def delete(self, key: str) -> bool:

        """Метод удаляет запись из кеша"""

        try:

            return bool(self.redis.client.delete(key))

        except RedisError as error:

            print(f"[Redis] Ошибка удаления: {error}")

            return False
        
    def get_ttl(self, key: str) -> int | None:

        """Метод возвращает время жизни записи"""

        try:
            return self.redis.client.ttl(key)

        except RedisError as error:

            print(f"[Redis] Ошибка получения TTL: {error}")

            return None

    def close(self) -> None:

        """Метод закрытия подключения к Redis"""

        self.redis.close()


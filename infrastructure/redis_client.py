"""
Модуль подключения к серверу Redis
"""

import os

from dotenv import load_dotenv
from redis import Redis
from redis.exceptions import RedisError

load_dotenv()

class RedisClient:

    def __init__(self):

        self.client = Redis(
            host=os.getenv("REDIS_HOST","127.0.0.1"),
            port=int(os.getenv("REDIS_PORT", "6379")),
            db=int(os.getenv("REDIS_DB", "0")),

            decode_responses=True,

            socket_connect_timeout=3,
            socket_timeout=3
        )

    def check_connection(self) -> bool:

        try:
            return self.client.ping()

        except RedisError as error:
            print(f"[Redis] Ошибка подключения: {error}")
            return False

    def close(self) -> None:

        self.client.close()



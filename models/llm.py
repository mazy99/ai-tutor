"""
Модуль взаимодействия с языковой моделью.
Поддерживает текстовую генерацию, структурированные
ответы, кеширование и повторные запросы.
"""

import os

from typing import TypeVar

from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

from openai import (
    OpenAI,
    APIStatusError,
    APITimeoutError,
    APIConnectionError,
    RateLimitError
)

from infrastructure.cache import CacheManager


load_dotenv()


T = TypeVar("T", bound=BaseModel)


class LLMClient:

    def __init__(self):

        self.model = os.environ["LLM_MODEL"]
        self.base_url = os.environ["LLM_BASE_URL"]
        self.api_key = os.environ["LLM_API_KEY"]

        self.temperature = float( os.getenv("LLM_TEMPERATURE", "0.1"))
        self.reasoning = os.getenv( "LLM_REASONING", "false" ).lower() == "true"

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=60.0,
            max_retries=0
        )

        self.cache = CacheManager()

    def generate( self, system_prompt: str, user_message: str ) -> str:
        """
        Метод выполняет обычную текстовую генерацию.
        """

        response = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            extra_body={
                "reasoning": {
                    "enabled": self.reasoning
                },
                "provider": {
                    "sort": "latency"
                }
            },
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_message
                }
            ]
        )

        content = response.choices[0].message.content

        if not content or not content.strip():
            raise ValueError("Получен пустой ответ от LLM")

        return content

    def generate_structured( self, system_prompt: str, user_message: str, schema: type[T], max_attempts: int = 3, use_cache: bool = False, cache_namespace: str = "default" ) -> T:
        """
        Метод выполняет структурированную генерацию
        с валидацией Pydantic и кешированием.
        """

        if max_attempts < 1:
            raise ValueError(
                "max_attempts должен быть больше 0"
            )

        cache_key = None

        json_schema = schema.model_json_schema()

        # Проверка наличия результата в Redis
        if use_cache and self.cache.enabled:

            cache_data = {
                "model": self.model,
                "base_url": self.base_url,
                "temperature": self.temperature,
                "reasoning": self.reasoning,
                "system_prompt": system_prompt,
                "user_message": user_message,
                "schema": json_schema
            }

            cache_key = self.cache.generate_key(
                namespace=cache_namespace,
                data=cache_data
            )

            cached_response = self.cache.get(
                key=cache_key,
                schema=schema
            )

            if cached_response is not None:
                return cached_response

        # Формирование сообщений для LLM
        messages = [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_message
            }
        ]

        # Отправка запроса к языковой модели
        for attempt in range(max_attempts):

            try:

                print(
                    f"\n[LLM] Запрос "
                    f"{attempt + 1}/{max_attempts}"
                )

                response = self.client.chat.completions.create(
                    model=self.model,
                    temperature=self.temperature,
                    extra_body={
                        "reasoning": {
                            "enabled": self.reasoning
                        },
                        "provider": {
                            "sort": "latency"
                        }
                    },
                    messages=messages,
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": schema.__name__,
                            "strict": True,
                            "schema": json_schema
                        }
                    }
                )

            except RateLimitError as error:

                print("[LLM] Превышен лимит запросов")
                print(
                    "Retry-After:",
                    error.response.headers.get("retry-after")
                )

                raise

            except APITimeoutError:

                print("[LLM] Превышено время ожидания")

                if attempt == max_attempts - 1:
                    raise

                continue

            except APIConnectionError:

                print("[LLM] Ошибка подключения к API")

                if attempt == max_attempts - 1:
                    raise

                continue

            except APIStatusError as error:

                print(
                    f"[LLM] HTTP-ошибка: {error.status_code}"
                )

                raise

            # Проверка наличия ответа
            if not response.choices:

                if attempt == max_attempts - 1:
                    raise ValueError("Отсутствуют варианты ответа")

                continue

            choice = response.choices[0]

            # Отладочная информация
            print("[LLM] Модель:", response.model)
            print("[LLM] Схема:", schema.__name__)
            print("[LLM] Причина завершения:", choice.finish_reason)
            print("[LLM] Использование токенов:", response.usage)

            content = choice.message.content

            # Проверка пустого ответа
            if not content or not content.strip():

                print("[LLM] Получен пустой ответ")

                if attempt == max_attempts - 1:
                    raise ValueError(
                        "Получен пустой ответ от LLM"
                    )

                continue

            # Валидация структурированного ответа
            try:

                result = schema.model_validate_json(content)

            except ValidationError as error:

                print(
                    f"[LLM] Ошибка валидации. "
                    f"Попытка {attempt + 1}/{max_attempts}"
                )

                if attempt == max_attempts - 1:
                    raise

                messages.append({
                    "role": "assistant",
                    "content": content
                })

                messages.append({
                    "role": "user",
                    "content": (
                        "Предыдущий результат не прошёл "
                        "валидацию. Повторно проанализируй "
                        "исходные данные и устрани ошибки.\n"
                        f"Ошибки: {error}"
                    )
                })

                continue

            # Сохранение корректного результата в Redis
            if cache_key is not None:

                self.cache.set(
                    key=cache_key,
                    value=result
                )

            return result

        raise RuntimeError(
            "Не удалось получить корректный ответ"
        )

    def close(self) -> None:
        """
        Закрывает подключения к Redis и API.
        """

        self.cache.close()
        self.client.close()
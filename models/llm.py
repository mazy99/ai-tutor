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

        self.provider = os.getenv("LLM_PROVIDER", "openrouter").strip().lower()

        self.temperature = float( os.getenv("LLM_TEMPERATURE", "0.1"))
        self.reasoning = os.getenv( "LLM_REASONING", "false" ).lower() == "true"

        self.folder_id = None

        if self.provider == "yandex":
            self.api_key = os.environ["YANDEX_API_KEY"]
            self.base_url = os.environ["YANDEX_BASE_URL"]
            self.folder_id = os.environ["YANDEX_FOLDER_ID"]

            model_name = os.environ["YANDEX_MODEL"]

            self.model = (
                f"gpt://{self.folder_id}/{model_name}"
            )

        elif self.provider == "openrouter":

            self.api_key = os.environ["OPENROUTER_API_KEY"]
            self.base_url = os.environ["OPENROUTER_BASE_URL"]
            self.model = os.environ["OPENROUTER_MODEL"]

        else:
            raise ValueError(
                f"Неизвестный провайдер: {self.provider}"
            )

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            project=self.folder_id,
            timeout=60.0,
            max_retries=0
        )
        self.cache = CacheManager()

    def generate( self, system_prompt: str, user_message: str) -> str:
        """
        Метод для обычной текстовой генерации.
        """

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

        content = self._request(messages)

        if not content.strip():
            raise ValueError("Получен пустой ответ от LLM")

        return content.strip()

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

                print("[LLM] Провайдер:", self.provider)
                print("[LLM] Схема:", schema.__name__)

                content = self._request(
                    messages=messages,
                    schema=schema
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

    def _request( self, messages: list[dict], schema: type[BaseModel] | None = None ) -> str:
        """
        Метод выполняет запрос к выбранному провайдеру.
        Возвращает текст ответа модели.
        """

        # Yandex AI Studio
        if self.provider == "yandex":

            params = {
                "model": self.model,
                "temperature": self.temperature,
                "instructions": messages[0]["content"],
                "input": messages[1:],
                "max_output_tokens": 32768,
                "store": False,
                "truncation": "disabled"
            }

            if schema is not None:

                params["text"] = {
                    "format": {
                        "type": "json_schema",
                        "name": schema.__name__,
                        "schema": schema.model_json_schema(),
                        "strict": True
                    }
                }

            response = self.client.responses.create(**params)

            print("[LLM] Статус:", response.status)
            print("[LLM] Токены:", response.usage)

            if response.status != "completed":
                raise ValueError(
                    f"Генерация не завершена: {response.status}"
                )

            return response.output_text or ""

        # OpenRouter
        elif self.provider == "openrouter":

            params = {
                "model": self.model,
                "temperature": self.temperature,
                "messages": messages,
                "extra_body": self._get_extra_body()
            }

            if schema is not None:

                params["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema.__name__,
                        "strict": True,
                        "schema": schema.model_json_schema()
                    }
                }

            response = self.client.chat.completions.create(**params)

            print("[LLM] Токены:", response.usage)

            if not response.choices:
                return ""

            return response.choices[0].message.content or ""

        raise ValueError(
            f"Неизвестный провайдер: {self.provider}"
        )

    def _get_extra_body(self) -> dict:
        """
        Формирует дополнительные параметры API
        в зависимости от выбранного провайдера.
        """

        if self.provider == "openrouter":

            return {
                "reasoning": {
                    "enabled": self.reasoning
                },
                "provider": {
                    "sort": "latency"
                }
            }

        return {}
    
    def close(self) -> None:
        """
        Закрывает подключения к Redis и API.
        """

        self.cache.close()
        self.client.close()
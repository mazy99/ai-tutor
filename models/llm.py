"""
Модуль взаимодействия  с llm 
"""

import os

from typing import TypeVar
from pydantic import ValidationError
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

class LLMClient:

    def __init__(self):
        self.model = os.environ["LLM_MODEL"]
        self.base_url = os.environ["LLM_BASE_URL"]
        self.api_key = os.environ["LLM_API_KEY"]
        self.temperature = float(os.getenv("LLM_TEMPERATURE", "0.1"))

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=60.0,
            max_retries=0
        )

    # def generate(self, system_prompt: str, user_message: str) -> str:

    #     response = self.client.chat.completions.create(
    #         model=self.model,
    #         temperature=self.temperature,
    #         messages=[
    #             {
    #                 "role": "system",
    #                 "content": system_prompt
    #             },
    #             {
    #                 "role": "user",
    #                 "content": user_message
    #             }
    #         ]
    #     )

    #     content = response.choices[0].message.content

    #     if not content:
    #         raise ValueError("Получен пустой ответ от LLM")

    #     return content

    T = TypeVar("T")

    def generate_structured(self, system_prompt: str, user_message: str, schema: type[T], max_attempts: int = 3) -> T:

        if max_attempts < 1:
              raise ValueError("max_attempts должен быть больше 0")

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

        for attempt in range(max_attempts):
              
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=self.temperature,
                messages=messages,
                response_format={
                    "type":"json_schema",
                    "json_schema": {
                        "name": schema.__name__,
                        "strict":True,
                        "schema": schema.model_json_schema()
                    }
                }

            )

            print("\n[LLM DEBUG]")
            print("Модель:", response.model)
            print("Причина завершения:", response.choices[0].finish_reason)
            print("Использование токенов:", response.usage)

            content = response.choices[0].message.content

            if not content or not content.strip():

                print("Получен пустой ответ")

                print(
                    response.model_dump_json(
                        indent=4,
                        exclude_none=True
                    )
                )

                raise ValueError("Получен пустой ответ от LLM")

            content = response.choices[0].message.content

            
            if not content:
                        raise ValueError("Получен пустой ответ от LLM")

            try:
                return schema.model_validate_json(content)

            except ValidationError as error:
                print(
                    f"Ошибка валидации. "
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
                        "логическую валидацию. "
                        "Повторно проанализируй исходные данные "
                        "и устрани противоречия.\n"
                        f"Ошибки: {error}"
                    )
                })
        
        raise RuntimeError("Не удалось получить корректный ответ")
        




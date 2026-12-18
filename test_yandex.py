"""
Тестирование подключения к Yandex AI Studio.
"""

import os
import time

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


folder_id = os.environ["YANDEX_FOLDER_ID"]
api_key = os.environ["YANDEX_API_KEY"]
model_name = os.environ["YANDEX_MODEL"]
base_url = os.environ["YANDEX_BASE_URL"]

temperature = float(
    os.getenv("YANDEX_TEMPERATURE", "0")
)


client = OpenAI(
    api_key=api_key,
    base_url=base_url,
    project=folder_id,
    timeout=60.0,
    max_retries=0
)


def test_generate():

    print("[Yandex] Отправка запроса...")
    print("[Yandex] Модель:", model_name)

    start_time = time.perf_counter()

    response = client.responses.create(
        model=f"gpt://{folder_id}/{model_name}",

        temperature=temperature,

        instructions=(
            "Ты интеллектуальный наставник по программированию. "
            "Отвечай на русском языке. "
            "Не предоставляй готовое решение задачи. "
            "Задай один наводящий вопрос."
        ),

        input=(
            "Мне необходимо найти максимальный элемент "
            "массива без использования max(). "
            "Я решил присвоить переменной maximum значение 0."
        ),

        max_output_tokens=32768,
        store=False,
        truncation="disabled"
    )

    elapsed_time = time.perf_counter() - start_time

    print("\nОтвет модели:")
    print(response.output_text)

    print("\nДиагностика:")
    print("Статус:", response.status)
    print("Модель:", response.model)
    print("Время ответа:", round(elapsed_time, 2), "сек.")
    print("Использование токенов:", response.usage)


if __name__ == "__main__":

    try:
        test_generate()

    finally:
        client.close()
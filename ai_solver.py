import os

from dotenv import load_dotenv
from openai import OpenAI


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-6.3-astra")


def is_configured():
    return bool(API_KEY)


def solve_question(question, options=None):
    if not API_KEY:
        raise RuntimeError("OPENAI_API_KEY is not configured")

    if not question or not question.strip():
        raise ValueError("Question is empty")

    options = options or []

    if options:
        options_text = "\n".join(
            f'{item["number"]}. {item["text"]}'
            for item in options
        )
    else:
        options_text = "Варианты ответа отсутствуют."

    prompt = f"""
Вопрос:
{question}

Варианты ответа:
{options_text}

Проанализируй вопрос и дай наиболее обоснованный ответ.

Правила:
1. Если варианты есть, выбери лучший вариант.
2. Если вариантов нет, сформулируй ответ самостоятельно.
3. Не выдумывай факты.
4. Если информации недостаточно, прямо укажи это.
5. Объясни выбор кратко.
6. Отвечай на русском языке.

Используй следующий формат:

ОТВЕТ:
...

ОБОСНОВАНИЕ:
...

УВЕРЕННОСТЬ:
Высокая / Средняя / Низкая
"""

    client = OpenAI(api_key=API_KEY)

    response = client.responses.create(
        model=MODEL,
        input=prompt,
    )

    return response.output_text.strip()

import os
import re

from dotenv import load_dotenv
from openai import OpenAI


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "qwen2.5:3b")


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
            f'{item.get("label") or item["number"]}. {item["text"]}'
            for item in options
        )
        prompt = f"""
Вопрос:
{question}

Варианты ответа:
{options_text}

Выбери один правильный вариант.
Верни только его полный текст без номера, буквы, пояснений и рассуждений.
"""
    else:
        prompt = f"""
Вопрос:
{question}

Это открытый вопрос без вариантов ответа.
Дай самостоятельный краткий ответ на русском языке.
Верни только ответ без пояснений, рассуждений и упоминания вариантов.
"""

    client = OpenAI(api_key=API_KEY, timeout=120)
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "Ты решаешь тесты. Возвращай только правильный ответ "
                    "без markdown, пояснений и хода рассуждений."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
        max_tokens=250,
    )

    answer = response.choices[0].message.content.strip()
    answer = re.sub(r"^\s*(?:ОТВЕТ|Ответ)\s*:\s*", "", answer)
    answer = answer.replace("**", "").strip()

    if not answer:
        raise RuntimeError("Model returned an empty answer")

    return answer.splitlines()[0].strip()

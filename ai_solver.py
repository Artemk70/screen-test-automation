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

Это открытый технический вопрос без вариантов ответа.
Дай точный ответ на русском языке из 3–5 предложений.
Сначала дай определение, затем раскрой ключевые аспекты и ответь на все части вопроса.
Если уместно, приведи короткий пример или команды.
Не выдумывай факты и не упоминай отсутствие вариантов.
Верни только сам ответ без описания своих рассуждений.
"""

    client = OpenAI(api_key=API_KEY, timeout=120)
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "Ты эксперт по Linux, DevOps и IT. Отвечай точно и по существу. "
                    "Для вопроса с вариантами возвращай только текст правильного варианта. "
                    "Для открытого вопроса давай полный, но компактный ответ. "
                    "Не используй markdown и не описывай ход рассуждений."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
        max_tokens=150 if options else 500,
    )

    answer = response.choices[0].message.content.strip()
    answer = re.sub(r"^\s*(?:ОТВЕТ|Ответ)\s*:\s*", "", answer)
    answer = answer.replace("**", "").strip()

    if not answer:
        raise RuntimeError("Model returned an empty answer")

    if options:
        return answer.splitlines()[0].strip()

    return answer

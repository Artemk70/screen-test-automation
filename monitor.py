import os
import re
import shutil
import subprocess
import textwrap
import time
from datetime import datetime
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

from ai_solver import solve_question
from question_parser import parse_question


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "captures"
IMAGE_PATH = OUTPUT_DIR / "latest.png"
ERROR_LOG = OUTPUT_DIR / "errors.log"
INTERVAL = 2
MAX_QUESTIONS = max(0, int(os.getenv("MAX_QUESTIONS", "0")))


def preprocess_image(image):
    if os.getenv("BROWSER_CROP", "0") == "1":
        image = image.crop(
            (
                0,
                int(image.height * 0.075),
                image.width,
                int(image.height * 0.74),
            )
        )

    if image.width < 800:
        image = image.resize(
            (image.width * 3, image.height * 3),
            Image.Resampling.LANCZOS,
        )

    image = ImageEnhance.Contrast(image).enhance(1.5)
    return image.filter(ImageFilter.SHARPEN)


def capture_screen():
    result = subprocess.run(
        ["adb", "exec-out", "screencap", "-p"],
        capture_output=True,
        timeout=10,
        check=True,
    )

    image = Image.open(BytesIO(result.stdout)).convert("RGB")
    image = preprocess_image(image)
    image.save(IMAGE_PATH)


def recognize_text():
    result = subprocess.run(
        [
            "tesseract",
            str(IMAGE_PATH),
            "stdout",
            "-l",
            "rus+eng",
            "--psm",
            "3",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=15,
        check=True,
    )
    return result.stdout.strip()


def is_probable_question(result):
    question = result["question"].strip()

    if len(question) < 10 or not any(char.isalpha() for char in question):
        return False

    if result["options"] or "?" in question:
        return True

    return question.casefold().startswith(
        (
            "напиши",
            "объясни",
            "опиши",
            "реши",
            "вычисли",
            "назови",
            "перечисли",
            "расскажи",
            "сравни",
            "приведи",
        )
    )


def question_signature(result):
    return " ".join(result["question"].casefold().split())


def resolve_answer(answer, options):
    answer = answer.strip()
    simplified = answer.rstrip(".").strip()

    for option in options:
        if simplified.casefold() == option["text"].casefold():
            return option["text"]

    if re.fullmatch(r"\d+", simplified):
        index = int(simplified) - 1
        if 0 <= index < len(options):
            return options[index]["text"]

    if re.fullmatch(r"[A-Za-zА-Яа-яЁё]", simplified):
        for option in options:
            label = option.get("label")
            if label and label.casefold() == simplified.casefold():
                return option["text"]

    normalized = answer.casefold()
    for option in options:
        text = option["text"].casefold()
        if len(text) >= 3 and text in normalized:
            return option["text"]

    return answer


def terminal_width():
    return max(40, min(shutil.get_terminal_size((100, 24)).columns, 100))


def print_wrapped(text, width):
    for line in text.splitlines() or [""]:
        print(
            textwrap.fill(
                line,
                width=width,
                break_long_words=False,
                break_on_hyphens=False,
            )
        )


def render_test(result, answer):
    width = terminal_width()
    print("\033[2J\033[H", end="")
    print_wrapped(result["question"], width)

    if result["options"]:
        print("\nВАРИАНТЫ:")
        for option in result["options"]:
            label = option["label"] or str(option["number"])
            print_wrapped(f'{label}. {option["text"]}', width)

    border = "═" * width
    print("\n" + border)
    print("ПРАВИЛЬНЫЙ ОТВЕТ".center(width))
    print(border)
    print("\033[1;33m", end="")
    print_wrapped(answer, width)
    print("\033[0m", end="")
    print(border, flush=True)


def log_error(error):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with ERROR_LOG.open("a", encoding="utf-8") as file:
        file.write(f"{datetime.now().isoformat()}: {error}\n")


def save_debug_snapshot(raw_text, result, number):
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    stem = f"question_{timestamp}_{number}"
    shutil.copyfile(IMAGE_PATH, OUTPUT_DIR / f"{stem}.png")
    (OUTPUT_DIR / f"{stem}.txt").write_text(
        f"RAW OCR:\n{raw_text}\n\nPARSED:\n{result!r}\n",
        encoding="utf-8",
    )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    last_signature = None
    processed_count = 0

    try:
        while True:
            start = time.monotonic()

            try:
                capture_screen()
                text = recognize_text()
                result = parse_question(text)

                if is_probable_question(result):
                    signature = question_signature(result)

                    if signature != last_signature:
                        save_debug_snapshot(
                            text,
                            result,
                            processed_count + 1,
                        )
                        answer = solve_question(
                            result["question"],
                            result["options"],
                        )
                        answer = resolve_answer(answer, result["options"])
                        render_test(result, answer)
                        last_signature = signature
                        processed_count += 1

                        if MAX_QUESTIONS and processed_count >= MAX_QUESTIONS:
                            break

            except Exception as error:
                log_error(error)

            elapsed = time.monotonic() - start
            time.sleep(max(0, INTERVAL - elapsed))

    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

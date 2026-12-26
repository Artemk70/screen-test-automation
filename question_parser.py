import re
from pathlib import Path


OPTION_PATTERN = re.compile(
    r"^\s*([A-Za-zА-Яа-яЁё]|\d+)(?:\s*[\.\):\-]\s+|\s+)(.+)$"
)

INLINE_OPTION_PATTERN = re.compile(
    r"(?<!\w)([A-Za-zА-Яа-яЁё]|\d+)\s*[\.\):\-]\s+"
)

UI_PATTERNS = [
    re.compile(r"^jutorplace\s*=?$", re.I),
    re.compile(r"^<\s*назад.*$", re.I),
    re.compile(r"^.*neurogymws\.tutorplace\.ru.*$", re.I),
    re.compile(r"^.*tproger\.ru.*$", re.I),
    re.compile(r"^.*koddo.*$", re.I),
    re.compile(r"^.*используем (?:куки|cookies).*$", re.I),
    re.compile(r"^.*выбери один ответ.*$", re.I),
    re.compile(r"^.*ответ зафиксирован.*$", re.I),
    re.compile(r"^.*следующий вопрос.*$", re.I),
    re.compile(r"^.*выйти из теста.*$", re.I),
    re.compile(r"^.*завершить тест.*$", re.I),
    re.compile(r"^.*уже есть аккаунт\??.*$", re.I),
    re.compile(r"^.*пройти ещ[её] раз.*$", re.I),
    re.compile(r"^нельзя\.\s*[\d\s»xX]*$", re.I),
    re.compile(r"^.*recruiter-ai\.ru.*$", re.I),
    re.compile(r"^.*дайте ответ.*устно.*$", re.I),
    re.compile(r"^.*сейчас не слышно звук.*$", re.I),
    re.compile(r"^.*начинается\.*.*$", re.I),
    re.compile(r"^.*[©®].*$", re.I),
]

RECRUITER_QUESTION_PATTERN = re.compile(
    r"[ВB][оo][nп][pр][оo][cс]\s*:\s*\d+\s*/\s*\d+",
    re.I,
)

NAV_WORDS = {"ЛОГИКА", "ПАМЯТЬ", "ФИГУРЫ", "ПРОФИЛЬ"}

UNMARKED_OPTIONS = {
    "совершенно верно",
    "скорее верно",
    "затрудняюсь ответить",
    "скорее неверно",
    "совершенно неверно",
}


def clean_lines(text):
    result = []

    for line in text.splitlines():
        line = line.strip()

        if not line:
            continue

        if any(pattern.match(line) for pattern in UI_PATTERNS):
            continue

        if line.upper() in NAV_WORDS:
            continue

        result.append(line)

    return result


def parse_recruiter_open_question(text):
    if "recruiter-ai.ru" not in text.casefold():
        return None

    if "устно" not in text.casefold():
        return None

    match = RECRUITER_QUESTION_PATTERN.search(text)
    if not match:
        return None

    tail = text[match.end():]
    question = re.split(
        r"Пожалуйста\s*,?\s*дайте\s+ответ",
        tail,
        maxsplit=1,
        flags=re.I,
    )[0]
    question = " ".join(question.split())

    if "?" in question:
        question = question.split("?", 1)[0].rstrip() + "?"

    question = re.sub(r"[CС]/[CС][OОD]", "CI/CD", question)
    question = re.sub(
        r"(?<!\w)(?:laC|IaC|ИаС)(?!\w)",
        "IaC",
        question,
    )

    if len(question) < 10 or not any(char.isalpha() for char in question):
        return None

    return {
        "question": question,
        "options": [],
        "question_type": "open_ended",
        "confidence": "unverified",
    }


def split_inline_options(line):
    matches = list(INLINE_OPTION_PATTERN.finditer(line))

    if len(matches) < 2:
        return [line]

    result = []
    prefix = line[:matches[0].start()].strip()

    if prefix:
        result.append(prefix)

    for index, match in enumerate(matches):
        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(line)
        )
        option_text = line[match.end():end].strip()
        result.append(f"{match.group(1)}. {option_text}")

    return result


def normalize_option_lines(text):
    result = []
    bullet_number = 0

    for line in text.splitlines():
        stripped = line.strip()

        if re.match(r"^[-•]\s+", stripped):
            stripped = re.sub(r"^[-•]\s+", "", stripped)
            parts = re.split(r"\s+[-•]\s+", stripped)

            for part in parts:
                if part.strip():
                    bullet_number += 1
                    result.append(f"{bullet_number}. {part.strip()}")
        else:
            result.extend(split_inline_options(line))

    return "\n".join(result)


def parse_paragraph_options(text):
    paragraphs = []

    for block in re.split(r"\n\s*\n", text):
        lines = clean_lines(block)
        paragraph = " ".join(lines).strip()

        if paragraph:
            paragraphs.append(paragraph)

    for index, paragraph in enumerate(paragraphs):
        if "?" not in paragraph:
            continue

        candidates = paragraphs[index + 1:]

        if len(candidates) < 2:
            continue

        if any(OPTION_PATTERN.match(candidate) for candidate in candidates):
            continue

        candidates = [
            re.sub(r"^[-•]\s+", "", candidate).strip()
            for candidate in candidates
        ]

        question_text = " ".join(paragraphs[:index + 1])
        question = question_text.split("?", 1)[0].rstrip() + "?"
        options = [
            {
                "number": number,
                "label": None,
                "text": candidate,
            }
            for number, candidate in enumerate(candidates, start=1)
        ]

        return {
            "question": question,
            "options": options,
            "question_type": "multiple_choice",
            "confidence": "unverified",
        }

    return None


def parse_question(text):
    recruiter_result = parse_recruiter_open_question(text)
    if recruiter_result is not None:
        return recruiter_result

    paragraph_result = parse_paragraph_options(text)
    if paragraph_result is not None:
        return paragraph_result

    text = normalize_option_lines(text)
    lines = clean_lines(text)
    matches = [OPTION_PATTERN.match(line) for line in lines]

    options_by_index = {}
    i = 0

    while i < len(lines):
        if not matches[i]:
            i += 1
            continue

        j = i

        while j < len(lines) and matches[j]:
            j += 1

        if j - i >= 2:
            for index in range(i, j):
                match = matches[index]

                options_by_index[index] = {
                    "label": match.group(1),
                    "text": match.group(2).strip(),
                }

        i = j

    question_lines = []

    for index, line in enumerate(lines):
        if index in options_by_index:
            continue

        if line.casefold() in UNMARKED_OPTIONS:
            options_by_index[index] = {
                "label": None,
                "text": line,
            }
        else:
            question_lines.append(line)

    options = []

    for number, index in enumerate(sorted(options_by_index), start=1):
        option = options_by_index[index]
        options.append({
            "number": number,
            "label": option["label"],
            "text": option["text"],
        })

    question = " ".join(question_lines).strip()

    if options:
        question_type = "multiple_choice"
    elif question:
        question_type = "open_ended"
    else:
        question_type = "unknown"

    return {
        "question": question,
        "options": options,
        "question_type": question_type,
        "confidence": "unverified",
    }


if __name__ == "__main__":
    sample_dir = Path(__file__).parent / "samples"

    for file_path in sorted(sample_dir.glob("*.txt")):
        print(f"\n{'=' * 60}")
        print(f"FILE: {file_path.name}")
        print("=" * 60)

        text = file_path.read_text(encoding="utf-8")
        result = parse_question(text)

        print("QUESTION:")
        print(result["question"])

        print("\nOPTIONS:")
        for option in result["options"]:
            label = f' [{option["label"]}]' if option["label"] else ""
            print(f'{option["number"]}.{label} {option["text"]}')

        print("\nTYPE:", result["question_type"])
        print("CONFIDENCE:", result["confidence"])

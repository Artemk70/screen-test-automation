import re
from pathlib import Path


OPTION_PATTERN = re.compile(
    r"^\s*([A-Za-zА-Яа-яЁё])\s*[\.\):\-]\s+(.+)$"
)

UI_PATTERNS = [
    re.compile(r"^jutorplace\s*=?$", re.I),
    re.compile(r"^<\s*назад.*$", re.I),
    re.compile(r"^.*neurogymws\.tutorplace\.ru.*$", re.I),
]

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


def parse_question(text):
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

import re
from pathlib import Path


OPTION_PATTERN = re.compile(
    r"^\s*([A-Za-zА-Яа-яЁё])[\.\):\-]?\s+(.+)$"
)

UI_PATTERNS = [
    re.compile(r"^jutorplace\s*=?$", re.I),
    re.compile(r"^<\s*назад.*$", re.I),
    re.compile(r"^.*neurogymws\.tutorplace\.ru.*$", re.I),
    re.compile(r"^с\)\s*.*$", re.I),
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

        words = set(re.findall(r"[А-ЯЁ]+", line.upper()))

        if len(words & NAV_WORDS) >= 2:
            continue

        result.append(line)

    return result


def parse_question(text):
    lines = clean_lines(text)
    matches = [OPTION_PATTERN.match(line) for line in lines]

    options = []
    option_indices = set()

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

                options.append({
                    "label": match.group(1),
                    "text": match.group(2).strip(),
                })

                option_indices.add(index)

        i = j

    question_lines = []

    for index, line in enumerate(lines):
        if index in option_indices:
            continue

        if line.lower() in UNMARKED_OPTIONS:
            options.append({
                "label": None,
                "text": line,
            })
        else:
            question_lines.append(line)

    return {
        "question": " ".join(question_lines).strip(),
        "options": options,
        "question_type": "multiple_choice" if options else "unknown",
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
            print(f'{option["label"]}: {option["text"]}')

        print("\nTYPE:", result["question_type"])
        print("CONFIDENCE:", result["confidence"])

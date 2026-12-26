
import subprocess
import sys
import time
from pathlib import Path

IMAGE_PATH = Path(__file__).resolve().parent / "captures" / "latest.png"
OCR_INTERVAL = 2


def recognize_text():
    result = subprocess.run(
        [
            "tesseract",
            str(IMAGE_PATH),
            "stdout",
            "-l",
            "rus+eng",
            "--psm",
            "6",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=15,
        check=True,
    )

    return result.stdout.strip()


def main():
    print("OCR monitoring started")
    print("Press Ctrl+C to stop")

    try:
        while True:
            start = time.monotonic()

            if not IMAGE_PATH.exists():
                print("Waiting for screenshot...")
            else:
                try:
                    text = recognize_text()

                    print("\n" + "=" * 50)
                    print(time.strftime("%H:%M:%S"))
                    print("=" * 50)
                    print(text if text else "[No text detected]")

                except subprocess.SubprocessError as error:
                    print(f"OCR error: {error}", file=sys.stderr)

            elapsed = time.monotonic() - start
            time.sleep(max(0, OCR_INTERVAL - elapsed))

    except KeyboardInterrupt:
        print("\nOCR monitoring stopped")


if __name__ == "__main__":
    main()


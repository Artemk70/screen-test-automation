
import subprocess
import sys
import time
from pathlib import Path
from io import BytesIO

from PIL import Image
from change_detector import ChangeDetector

OUTPUT_DIR = Path.home() / "phone-test" / "captures"
IMAGE_PATH = OUTPUT_DIR / "latest.png"

INTERVAL = 2


def capture_screen():
    result = subprocess.run(
        ["adb", "exec-out", "screencap", "-p"],
        capture_output=True,
        timeout=10,
        check=True,
    )

    image = Image.open(BytesIO(result.stdout)).convert("RGB")
    image.save(IMAGE_PATH)

    return image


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
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    detector = ChangeDetector()
    counter = 0

    print("Android screen monitoring started")
    print("Capture + OCR + change detection")
    print("Press Ctrl+C to stop")

    try:
        while True:
            start = time.monotonic()

            try:
                image = capture_screen()
                text = recognize_text()
                counter += 1

                if detector.has_changed(text):
                    print("\n" + "=" * 60)
                    print(f"NEW CONTENT | Frame: {counter}")
                    print(f"Resolution: {image.width}x{image.height}")
                    print(time.strftime("%H:%M:%S"))
                    print("=" * 60)
                    print(text)
                    sys.stdout.flush()

            except (
                subprocess.SubprocessError,
                OSError,
                ValueError,
            ) as error:
                print(f"Error: {error}", file=sys.stderr)

            elapsed = time.monotonic() - start
            time.sleep(max(0, INTERVAL - elapsed))

    except KeyboardInterrupt:
        print("\nMonitoring stopped")


if __name__ == "__main__":
    main()

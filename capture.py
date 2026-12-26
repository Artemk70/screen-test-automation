
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image
from io import BytesIO

OUTPUT_DIR = Path(__file__).resolve().parent / "captures"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CAPTURE_INTERVAL = 2


def capture_screen():
    result = subprocess.run(
        ["adb", "exec-out", "screencap", "-p"],
        capture_output=True,
        timeout=10,
        check=True,
    )

    image = Image.open(BytesIO(result.stdout)).convert("RGB")
    return image


def main():
    print("Android screen capture started")
    print("Press Ctrl+C to stop")

    counter = 0

    try:
        while True:
            image = capture_screen()

            counter += 1
            filename = OUTPUT_DIR / "latest.png"

            image.save(filename)

            print(
                f"[{time.strftime('%H:%M:%S')}] "
                f"Frame {counter}: "
                f"{image.width}x{image.height}"
            )

            time.sleep(CAPTURE_INTERVAL)

    except KeyboardInterrupt:
        print("\nCapture stopped")

    except Exception as error:
        print(f"Capture error: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

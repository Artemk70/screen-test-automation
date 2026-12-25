
import hashlib


class ChangeDetector:
    def __init__(self):
        self.previous_hash = None

    def has_changed(self, text):
        normalized = " ".join(text.split())

        if not normalized:
            return False

        current_hash = hashlib.sha256(
            normalized.encode("utf-8")
        ).hexdigest()

        if current_hash == self.previous_hash:
            return False

        self.previous_hash = current_hash
        return True


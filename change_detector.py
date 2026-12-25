import hashlib


class ChangeDetector:
    def __init__(self):
        self.seen_hashes = set()

    def has_changed(self, text):
        normalized = " ".join(text.split())

        if not normalized:
            return False

        current_hash = hashlib.sha256(
            normalized.encode("utf-8")
        ).hexdigest()

        if current_hash in self.seen_hashes:
            return False

        self.seen_hashes.add(current_hash)
        return True

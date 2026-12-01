from .paths import atomic, inside
from .hashing import digest


class Cache:
    def __init__(self, root, enabled=True):
        self.root, self.enabled = root, enabled

    def get(self, category, key, suffix, fetch, validate, reuse=True):
        path = inside(self.root, category, digest(key.encode()) + suffix)
        if reuse and self.enabled and path.exists():
            data = path.read_bytes()
            try:
                validate(data)
                return path, data
            except ValueError:
                pass
        data = fetch(key)
        validate(data)
        atomic(path, data)
        return path, data

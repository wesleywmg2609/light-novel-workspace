from hashlib import sha256


def digest(data):
    return sha256(data).hexdigest()

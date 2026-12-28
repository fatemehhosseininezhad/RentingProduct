from pwdlib import PasswordHash


class Argon2PasswordHasher:
    def __init__(self):
        self.password_hash = PasswordHash.recommended()

    def hash(self, password: str) -> str:
        if not isinstance(password, str) or not password:
            raise ValueError("Password cannot be empty.")
        return self.password_hash.hash(password)

    def verify(self, password: str, password_hash: str | None) -> bool:
        if not password or password_hash is None:
            self.password_hash.hash("invalid-password-timing-check")
            return False
        try:
            return self.password_hash.verify(password, password_hash)
        except (TypeError, ValueError):
            return False

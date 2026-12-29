from typing import Protocol


class FileStorage(Protocol):
    def store(self, content: bytes, extension: str) -> str:
        ...

    def read(self, storage_key: str) -> tuple[bytes, str]:
        ...

    def discard(self, storage_key: str) -> None:
        ...

    def schedule_delete(self, storage_key: str) -> None:
        ...

    def commit(self) -> None:
        ...

    def rollback(self) -> None:
        ...

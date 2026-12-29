from typing import Protocol


class FileStorage(Protocol):
    def store(self, content: bytes, extension: str) -> str:
        ...

    def delete(self, file_path: str) -> None:
        ...

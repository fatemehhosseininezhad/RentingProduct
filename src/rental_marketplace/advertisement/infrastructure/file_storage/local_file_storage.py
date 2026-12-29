import os
from pathlib import Path
from uuid import uuid4


class LocalFileStorage:
    _ALLOWED_EXTENSIONS = {"jpg", "png", "webp"}

    def __init__(self, root: str | Path | None = None):
        configured_root = root or os.getenv(
            "ADVERTISEMENT_IMAGE_STORAGE_PATH", "./advertisement_images"
        )
        self.root = Path(configured_root).expanduser().resolve()

    def store(self, content: bytes, extension: str) -> str:
        if extension not in self._ALLOWED_EXTENSIONS:
            raise ValueError("Unsupported image extension.")
        self.root.mkdir(parents=True, exist_ok=True)
        file_path = f"{uuid4().hex}.{extension}"
        target = self.root / file_path
        try:
            with target.open("xb") as image_file:
                image_file.write(content)
        except Exception:
            target.unlink(missing_ok=True)
            raise
        return file_path

    def delete(self, file_path: str) -> None:
        relative_path = Path(file_path)
        if (
            relative_path.is_absolute()
            or len(relative_path.parts) != 1
            or relative_path.name != file_path
            or file_path in {"", ".", ".."}
        ):
            raise ValueError("Invalid stored image path.")
        (self.root / relative_path).unlink(missing_ok=True)

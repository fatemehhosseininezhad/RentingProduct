from pathlib import Path
from threading import Lock
from uuid import uuid4

from rental_marketplace.config.settings import get_settings


class LocalFileStorage:
    _failed_deletes: set[tuple[str, str]] = set()
    _failed_deletes_lock = Lock()
    _CONTENT_TYPES = {
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
        "webp": "image/webp",
    }

    def __init__(self, root: str | Path | None = None):
        configured_root = root or get_settings().advertisement_image_storage_path
        self.root = Path(configured_root).expanduser().resolve()
        self._created: set[str] = set()
        self._pending_deletes: set[str] = set()

    def store(self, content: bytes, extension: str) -> str:
        if extension not in {"jpg", "png", "webp"}:
            raise ValueError("Unsupported image extension.")
        self.root.mkdir(parents=True, exist_ok=True)
        file_path = f"{uuid4().hex}.{extension}"
        target = self.root / file_path
        try:
            with target.open("xb") as image_file:
                image_file.write(content)
        except Exception:
            try:
                target.unlink(missing_ok=True)
            except OSError:
                self._queue_failed_delete(file_path)
            raise
        self._created.add(file_path)
        return file_path

    def read(self, storage_key: str) -> tuple[bytes, str]:
        path = self._path(storage_key)
        extension = path.suffix.lstrip(".").lower()
        content_type = self._CONTENT_TYPES.get(extension)
        if content_type is None:
            raise ValueError("Unsupported image extension.")
        return path.read_bytes(), content_type

    def discard(self, storage_key: str) -> None:
        try:
            self._path(storage_key).unlink(missing_ok=True)
        except OSError:
            self._queue_failed_delete(storage_key)
            raise
        self._created.discard(storage_key)
        self._clear_failed_delete(storage_key)

    def schedule_delete(self, storage_key: str) -> None:
        self._path(storage_key)
        self._pending_deletes.add(storage_key)

    def commit(self) -> None:
        self._created.clear()
        root_key = str(self.root)
        with self._failed_deletes_lock:
            storage_keys = set(self._pending_deletes)
            storage_keys.update(
                key for root, key in self._failed_deletes if root == root_key
            )
        failures = []
        for storage_key in storage_keys:
            try:
                self._path(storage_key).unlink(missing_ok=True)
            except OSError as error:
                failures.append(error)
                with self._failed_deletes_lock:
                    self._failed_deletes.add((root_key, storage_key))
            else:
                self._pending_deletes.discard(storage_key)
                with self._failed_deletes_lock:
                    self._failed_deletes.discard((root_key, storage_key))
        if failures:
            raise ExceptionGroup("Could not delete advertisement image files.", failures)

    def rollback(self) -> None:
        failures = []
        for storage_key in tuple(self._created):
            try:
                self._path(storage_key).unlink(missing_ok=True)
                self._created.discard(storage_key)
                self._clear_failed_delete(storage_key)
            except OSError as error:
                failures.append(error)
                self._queue_failed_delete(storage_key)
        self._pending_deletes.clear()
        if failures:
            raise ExceptionGroup("Could not clean up uploaded advertisement images.", failures)

    def _queue_failed_delete(self, storage_key: str) -> None:
        with self._failed_deletes_lock:
            self._failed_deletes.add((str(self.root), storage_key))

    def _clear_failed_delete(self, storage_key: str) -> None:
        with self._failed_deletes_lock:
            self._failed_deletes.discard((str(self.root), storage_key))

    def _path(self, storage_key: str) -> Path:
        relative_path = Path(storage_key)
        if (
            relative_path.is_absolute()
            or len(relative_path.parts) != 1
            or relative_path.name != storage_key
            or storage_key in {"", ".", ".."}
        ):
            raise ValueError("Invalid stored image path.")
        return self.root / relative_path

from pathlib import Path

import pytest

import rental_marketplace.composition_root as composition_root
from rental_marketplace.advertisement.infrastructure.file_storage.local_file_storage import (
    LocalFileStorage,
)


class Session:
    def __init__(self, fail_commit=False):
        self.fail_commit = fail_commit
        self.rolled_back = False
        self.closed = False

    def commit(self):
        if self.fail_commit:
            raise RuntimeError("database commit failed")

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True


def configure_scope(monkeypatch, storage, session):
    monkeypatch.setattr(composition_root, "create_session", lambda: session)
    monkeypatch.setattr(composition_root, "_get_local_file_storage", lambda: storage)


def test_upload_file_is_removed_when_outer_database_commit_fails(monkeypatch, tmp_path):
    storage = LocalFileStorage(tmp_path)
    session = Session(fail_commit=True)
    configure_scope(monkeypatch, storage, session)

    with pytest.raises(RuntimeError, match="database commit failed"):
        with composition_root.application_scope() as application:
            storage_key = application.file_storage.store(b"image", "png")

    assert not (tmp_path / storage_key).exists()
    assert session.rolled_back and session.closed


def test_pending_delete_keeps_original_file_when_database_commit_fails(
    monkeypatch, tmp_path
):
    storage = LocalFileStorage(tmp_path)
    storage_key = storage.store(b"image", "png")
    storage.commit()
    session = Session(fail_commit=True)
    configure_scope(monkeypatch, storage, session)

    with pytest.raises(RuntimeError, match="database commit failed"):
        with composition_root.application_scope() as application:
            application.file_storage.schedule_delete(storage_key)

    assert (tmp_path / storage_key).read_bytes() == b"image"
    assert not storage._pending_deletes


def test_pending_delete_runs_only_after_database_commit(monkeypatch, tmp_path):
    storage = LocalFileStorage(tmp_path)
    storage_key = storage.store(b"image", "png")
    storage.commit()
    session = Session()
    configure_scope(monkeypatch, storage, session)

    with composition_root.application_scope() as application:
        application.file_storage.schedule_delete(storage_key)
        assert (tmp_path / storage_key).exists()

    assert not (tmp_path / storage_key).exists()


def test_failed_physical_delete_raises_and_remains_queued(monkeypatch, tmp_path):
    storage = LocalFileStorage(tmp_path)
    storage_key = storage.store(b"image", "png")
    storage.commit()
    storage.schedule_delete(storage_key)
    real_unlink = Path.unlink

    def fail_for_target(path, missing_ok=False):
        if path.name == storage_key:
            raise PermissionError("file is locked")
        return real_unlink(path, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", fail_for_target)

    with pytest.raises(ExceptionGroup) as error:
        storage.commit()

    assert (tmp_path / storage_key).read_bytes() == b"image"
    assert storage_key in storage._pending_deletes
    assert "file is locked" in str(error.value.exceptions[0])

    monkeypatch.undo()
    LocalFileStorage(tmp_path).commit()
    assert not (tmp_path / storage_key).exists()

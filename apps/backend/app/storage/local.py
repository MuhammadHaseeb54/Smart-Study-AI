from collections.abc import Iterator
import os
from pathlib import Path
import tempfile

from app.storage.base import StorageError, StorageObjectNotFoundError, StorageProvider


class LocalStorageProvider(StorageProvider):
    provider_name = "local"

    def __init__(self, base_dir: str | Path) -> None:
        self.root = Path(base_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve_safe_path(self, key: str) -> Path:
        if not key or key.startswith("/") or key.startswith("\\") or ".." in Path(key).parts:
            raise StorageError("Invalid storage key.")
        normalized = key.replace("\\", "/")
        candidate = (self.root / normalized).resolve()
        if not candidate.is_relative_to(self.root):
            raise StorageError("Storage path traversal attempt blocked.")
        return candidate

    def save_file(self, key: str, data: bytes, content_type: str) -> str:
        target = self._resolve_safe_path(key)
        target.parent.mkdir(parents=True, exist_ok=True)

        # Atomic write via temporary file in target directory to avoid partial writes
        fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix=".upload_")
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            os.replace(tmp_name, target)
        except Exception as exc:
            if os.path.exists(tmp_name):
                try:
                    os.remove(tmp_name)
                except OSError:
                    pass
            raise StorageError(f"Failed to store file locally: {exc}") from exc

        return key.replace("\\", "/")

    def open_stream(self, key: str, chunk_size: int = 65536) -> tuple[Iterator[bytes], int]:
        target = self._resolve_safe_path(key)
        if not target.is_file():
            raise StorageObjectNotFoundError("Stored document could not be found.")
        size = target.stat().st_size

        def _iterator() -> Iterator[bytes]:
            with open(target, "rb") as handle:
                while True:
                    chunk = handle.read(chunk_size)
                    if not chunk:
                        break
                    yield chunk

        return _iterator(), size

    def exists(self, key: str) -> bool:
        try:
            return self._resolve_safe_path(key).is_file()
        except StorageError:
            return False

    def delete_file(self, key: str) -> None:
        try:
            target = self._resolve_safe_path(key)
        except StorageError:
            return
        if target.is_file():
            try:
                target.unlink()
            except OSError:
                pass

    def generate_signed_url(
        self,
        key: str,
        *,
        expires_in: int = 300,
        download_filename: str | None = None,
        inline: bool = True,
    ) -> str | None:
        # Local files are always served via authenticated FastAPI streaming endpoints.
        return None

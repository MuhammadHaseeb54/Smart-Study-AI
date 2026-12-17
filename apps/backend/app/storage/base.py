from abc import ABC, abstractmethod
from collections.abc import Iterator


class StorageError(RuntimeError):
    """Raised when a storage read/write operation fails."""


class StorageObjectNotFoundError(FileNotFoundError):
    """Raised when a requested stored object does not exist."""


class StorageProvider(ABC):
    provider_name: str = "abstract"

    @abstractmethod
    def save_file(self, key: str, data: bytes, content_type: str) -> str:
        """Persist bytes at `key` and return the canonical storage key."""

    @abstractmethod
    def open_stream(self, key: str, chunk_size: int = 65536) -> tuple[Iterator[bytes], int]:
        """Return a streaming byte iterator and total byte length for `key`."""

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Return True if `key` exists in storage."""

    @abstractmethod
    def delete_file(self, key: str) -> None:
        """Delete `key` if it exists (idempotent)."""

    @abstractmethod
    def generate_signed_url(
        self,
        key: str,
        *,
        expires_in: int = 300,
        download_filename: str | None = None,
        inline: bool = True,
    ) -> str | None:
        """Return a presigned download URL for cloud providers, or None for local streaming."""

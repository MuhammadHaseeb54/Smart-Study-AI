from collections.abc import Iterator
from urllib.parse import quote

import httpx

from app.storage.base import StorageError, StorageObjectNotFoundError, StorageProvider

VERCEL_BLOB_API_BASE = "https://blob.vercel-storage.com"
VERCEL_BLOB_API_VERSION = "7"


def _derive_public_base_url(token: str, explicit_base_url: str | None = None) -> str:
    if explicit_base_url:
        return explicit_base_url.rstrip("/")
    # Token format: vercel_blob_rw_<STORE_ID>_<RANDOM_SECRET>
    parts = token.split("_")
    if len(parts) >= 4 and parts[0] == "vercel" and parts[1] == "blob":
        store_id = parts[3].lower()
        if store_id:
            return f"https://{store_id}.public.blob.vercel-storage.com"
    raise StorageError(
        "Unable to derive Vercel Blob public base URL from BLOB_READ_WRITE_TOKEN; "
        "set BLOB_PUBLIC_BASE_URL explicitly."
    )


class VercelBlobStorageProvider(StorageProvider):
    """Vercel Blob public CDN storage provider using HTTP API via httpx."""

    provider_name = "vercel_blob"

    def __init__(
        self,
        *,
        token: str,
        public_base_url: str | None = None,
        timeout_seconds: float = 60.0,
    ) -> None:
        if not token:
            raise StorageError(
                "BLOB_READ_WRITE_TOKEN must be configured when STORAGE_PROVIDER=vercel_blob."
            )
        self.token = token.strip()
        self.public_base_url = _derive_public_base_url(self.token, public_base_url)
        self.timeout_seconds = timeout_seconds

    def _clean_key(self, key: str) -> str:
        clean = key.lstrip("/").replace("\\", "/")
        if not clean or ".." in clean.split("/"):
            raise StorageError("Invalid storage key.")
        return clean

    def _encode_key(self, key: str) -> str:
        clean = self._clean_key(key)
        # Match Vercel Blob CDN pathname encoding (encodes spaces, parentheses, etc.).
        return quote(clean, safe="/-_.~")

    def _public_url(self, key: str) -> str:
        return f"{self.public_base_url}/{self._encode_key(key)}"

    def _auth_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "x-api-version": VERCEL_BLOB_API_VERSION,
        }

    def save_file(self, key: str, data: bytes, content_type: str) -> str:
        clean = self._clean_key(key)
        encoded = self._encode_key(clean)
        headers = {
            **self._auth_headers(),
            "x-content-type": content_type or "application/octet-stream",
            "x-add-random-suffix": "0",
            "x-allow-overwrite": "1",
        }
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.put(
                    f"{VERCEL_BLOB_API_BASE}/{encoded}",
                    content=data,
                    headers=headers,
                )
            if resp.status_code >= 400:
                raise StorageError(
                    f"Vercel Blob upload failed ({resp.status_code}): {resp.text[:300]}"
                )
            return clean
        except httpx.HTTPError as exc:
            raise StorageError(f"Vercel Blob upload failed: {exc}") from exc

    def open_stream(self, key: str, chunk_size: int = 65536) -> tuple[Iterator[bytes], int]:
        url = self._public_url(key)
        client = httpx.Client(timeout=self.timeout_seconds, follow_redirects=True)
        try:
            req = client.build_request("GET", url)
            resp = client.send(req, stream=True)
            if resp.status_code == 404:
                resp.close()
                client.close()
                raise StorageObjectNotFoundError("Stored document could not be found.")
            if resp.status_code >= 400:
                body = resp.read().decode("utf-8", errors="ignore")[:200]
                resp.close()
                client.close()
                raise StorageError(f"Vercel Blob read failed ({resp.status_code}): {body}")
            size = int(resp.headers.get("content-length") or 0)
        except StorageObjectNotFoundError:
            raise
        except StorageError:
            raise
        except httpx.HTTPError as exc:
            client.close()
            raise StorageError(f"Vercel Blob read failed: {exc}") from exc

        def _iterator() -> Iterator[bytes]:
            try:
                for chunk in resp.iter_bytes(chunk_size=chunk_size):
                    if chunk:
                        yield chunk
            finally:
                resp.close()
                client.close()

        return _iterator(), size

    def exists(self, key: str) -> bool:
        try:
            url = self._public_url(key)
            with httpx.Client(timeout=15.0, follow_redirects=True) as client:
                resp = client.head(url)
            return resp.status_code == 200
        except Exception:
            return False

    def delete_file(self, key: str) -> None:
        try:
            url = self._public_url(key)
            with httpx.Client(timeout=30.0) as client:
                client.post(
                    f"{VERCEL_BLOB_API_BASE}/delete",
                    json={"urls": [url]},
                    headers=self._auth_headers(),
                )
        except Exception:
            pass

    def generate_signed_url(
        self,
        key: str,
        *,
        expires_in: int = 300,
        download_filename: str | None = None,
        inline: bool = True,
    ) -> str | None:
        url = self._public_url(key)
        if not inline:
            return f"{url}?download=1"
        return url

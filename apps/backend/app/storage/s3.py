from collections.abc import Iterator

import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import ClientError

from app.storage.base import StorageError, StorageObjectNotFoundError, StorageProvider


class S3StorageProvider(StorageProvider):
    provider_name = "s3"

    def __init__(
        self,
        *,
        bucket_name: str,
        region: str = "auto",
        endpoint_url: str | None = None,
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
    ) -> None:
        if not bucket_name:
            raise StorageError("S3_BUCKET_NAME must be configured when STORAGE_PROVIDER=s3.")
        self.bucket_name = bucket_name
        self.client = boto3.client(
            "s3",
            region_name=region,
            endpoint_url=endpoint_url or None,
            aws_access_key_id=access_key_id or None,
            aws_secret_access_key=secret_access_key or None,
            config=BotoConfig(signature_version="s3v4"),
        )

    def save_file(self, key: str, data: bytes, content_type: str) -> str:
        clean_key = key.lstrip("/").replace("\\", "/")
        try:
            self.client.put_object(
                Bucket=self.bucket_name,
                Key=clean_key,
                Body=data,
                ContentType=content_type,
            )
            return clean_key
        except ClientError as exc:
            raise StorageError(f"S3 upload failed: {exc}") from exc

    def open_stream(self, key: str, chunk_size: int = 65536) -> tuple[Iterator[bytes], int]:
        clean_key = key.lstrip("/").replace("\\", "/")
        try:
            obj = self.client.get_object(Bucket=self.bucket_name, Key=clean_key)
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code in {"NoSuchKey", "404", "NotFound"}:
                raise StorageObjectNotFoundError("Stored document could not be found.") from exc
            raise StorageError(f"S3 read failed: {exc}") from exc

        body = obj["Body"]
        size = int(obj.get("ContentLength", 0))

        def _iterator() -> Iterator[bytes]:
            try:
                for chunk in body.iter_chunks(chunk_size=chunk_size):
                    if chunk:
                        yield chunk
            finally:
                body.close()

        return _iterator(), size

    def exists(self, key: str) -> bool:
        clean_key = key.lstrip("/").replace("\\", "/")
        try:
            self.client.head_object(Bucket=self.bucket_name, Key=clean_key)
            return True
        except ClientError:
            return False

    def delete_file(self, key: str) -> None:
        clean_key = key.lstrip("/").replace("\\", "/")
        try:
            self.client.delete_object(Bucket=self.bucket_name, Key=clean_key)
        except ClientError:
            pass

    def generate_signed_url(
        self,
        key: str,
        *,
        expires_in: int = 300,
        download_filename: str | None = None,
        inline: bool = True,
    ) -> str | None:
        clean_key = key.lstrip("/").replace("\\", "/")
        disposition_mode = "inline" if inline else "attachment"
        params: dict[str, str] = {"Bucket": self.bucket_name, "Key": clean_key}
        if download_filename:
            params["ResponseContentDisposition"] = f'{disposition_mode}; filename="{download_filename}"'
        try:
            return self.client.generate_presigned_url(
                "get_object",
                Params=params,
                ExpiresIn=expires_in,
            )
        except ClientError as exc:
            raise StorageError(f"Failed to generate signed URL: {exc}") from exc

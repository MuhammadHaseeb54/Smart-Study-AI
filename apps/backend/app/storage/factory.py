from app.core.config import get_settings
from app.storage.base import StorageProvider
from app.storage.local import LocalStorageProvider
from app.storage.s3 import S3StorageProvider
from app.storage.vercel_blob import VercelBlobStorageProvider


def get_storage_provider() -> StorageProvider:
    settings = get_settings()
    if settings.STORAGE_PROVIDER == "vercel_blob":
        return VercelBlobStorageProvider(
            token=settings.BLOB_READ_WRITE_TOKEN or "",
            public_base_url=settings.BLOB_PUBLIC_BASE_URL,
        )
    if settings.STORAGE_PROVIDER == "s3":
        return S3StorageProvider(
            bucket_name=settings.S3_BUCKET_NAME or "",
            region=settings.S3_REGION,
            endpoint_url=settings.S3_ENDPOINT_URL,
            access_key_id=settings.S3_ACCESS_KEY_ID,
            secret_access_key=settings.S3_SECRET_ACCESS_KEY,
        )
    return LocalStorageProvider(settings.LOCAL_STORAGE_PATH)

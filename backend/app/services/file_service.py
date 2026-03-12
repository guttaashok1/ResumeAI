"""
File storage service — saves to local ./uploads/ in mock mode, Cloudflare R2 in prod.
Set USE_MOCK_STORAGE=false and provide R2 credentials to use real storage.
"""
import logging
import os
import uuid
from pathlib import Path

from app.config import settings

logger = logging.getLogger(__name__)

UPLOADS_DIR = Path(__file__).parent.parent.parent / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)


def _local_path(key: str) -> Path:
    return UPLOADS_DIR / key.replace("/", "_")


def upload_file(file_bytes: bytes, key: str, content_type: str = "application/octet-stream") -> str:
    """Upload file and return its storage key."""
    if settings.use_mock_storage:
        path = _local_path(key)
        path.write_bytes(file_bytes)
        logger.info(f"[MOCK STORAGE] Saved {len(file_bytes)} bytes → {path}")
        return key

    import boto3
    from botocore.config import Config

    s3 = boto3.client(
        "s3",
        endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key,
        config=Config(signature_version="s3v4"),
        region_name="auto",
    )
    s3.put_object(
        Bucket=settings.r2_bucket_name,
        Key=key,
        Body=file_bytes,
        ContentType=content_type,
    )
    return key


def download_file(key: str) -> bytes:
    """Download file bytes by key."""
    if settings.use_mock_storage:
        path = _local_path(key)
        if path.exists():
            return path.read_bytes()
        logger.warning(f"[MOCK STORAGE] File not found: {key}")
        return b""

    import boto3
    from botocore.config import Config

    s3 = boto3.client(
        "s3",
        endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key,
        config=Config(signature_version="s3v4"),
        region_name="auto",
    )
    response = s3.get_object(Bucket=settings.r2_bucket_name, Key=key)
    return response["Body"].read()


def delete_file(key: str) -> None:
    """Delete a file by key."""
    if settings.use_mock_storage:
        path = _local_path(key)
        if path.exists():
            path.unlink()
        return

    import boto3
    from botocore.config import Config

    s3 = boto3.client(
        "s3",
        endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key,
        config=Config(signature_version="s3v4"),
        region_name="auto",
    )
    s3.delete_object(Bucket=settings.r2_bucket_name, Key=key)


def generate_key(prefix: str, user_id: str, extension: str) -> str:
    """Generate a unique storage key."""
    unique = str(uuid.uuid4())[:8]
    return f"{prefix}/{user_id}/{unique}.{extension}"

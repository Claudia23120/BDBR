import uuid
from urllib.parse import quote

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from fastapi import HTTPException, status

from app.core.settings import get_settings
from app.services.file_rules import SIGNATURE_BYTES


class StoredObject:
    def __init__(self, size: int, content_type: str) -> None:
        self.size = size
        self.content_type = content_type


class Storage:
    """Object storage through the S3 API (Cloudflare R2, Backblaze B2, ...). Keys never leave
    the backend."""

    def __init__(self) -> None:
        settings = get_settings()
        self._bucket = settings.r2_bucket
        self._expires = settings.r2_presign_expires_seconds
        self._client = boto3.client(
            "s3",
            endpoint_url=settings.storage_endpoint_url,
            aws_access_key_id=settings.r2_access_key_id,
            aws_secret_access_key=settings.r2_secret_access_key,
            region_name=settings.r2_region,
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                # Recent boto3 adds checksum headers that R2/B2 presigned PUTs don't expect
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        )

    def presign_put(self, key: str, content_type: str, size: int) -> str:
        # Content-Length is part of the signature, so R2 rejects any other size.
        return self._client.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": self._bucket,
                "Key": key,
                "ContentType": content_type,
                "ContentLength": size,
            },
            ExpiresIn=self._expires,
        )

    def presign_get(self, key: str, filename: str) -> str:
        disposition = f"attachment; filename*=UTF-8''{quote(filename)}"
        return self._client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self._bucket,
                "Key": key,
                "ResponseContentDisposition": disposition,
            },
            ExpiresIn=self._expires,
        )

    def stat(self, key: str) -> StoredObject | None:
        try:
            head = self._client.head_object(Bucket=self._bucket, Key=key)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in {"404", "NoSuchKey", "NotFound"}:
                return None
            raise
        return StoredObject(head["ContentLength"], head.get("ContentType", ""))

    def read_head(self, key: str) -> bytes:
        response = self._client.get_object(
            Bucket=self._bucket, Key=key, Range=f"bytes=0-{SIGNATURE_BYTES - 1}"
        )
        return response["Body"].read()

    def delete(self, key: str) -> None:
        self._client.delete_object(Bucket=self._bucket, Key=key)


def new_key(event_id: uuid.UUID, file_id: uuid.UUID) -> str:
    # The key never contains the user's filename: it can't be used to escape the prefix.
    return f"events/{event_id}/{file_id}"


def get_storage() -> Storage:
    if not get_settings().storage_configured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "File storage is not configured")
    return Storage()


def get_optional_storage() -> Storage | None:
    """For flows that must not fail when storage is down or not configured."""
    return Storage() if get_settings().storage_configured else None

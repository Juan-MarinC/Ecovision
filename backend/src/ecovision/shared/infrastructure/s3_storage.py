from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError


class S3Storage:
    """Adaptador S3 (ADR-0006). Probado con SeaweedFS; sirve igual para cualquier S3."""

    def __init__(self, endpoint_url: str, access_key: str, secret_key: str) -> None:
        self._client: Any = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name="us-east-1",
            config=Config(
                s3={"addressing_style": "path"},
                signature_version="s3v4",
                retries={"max_attempts": 3},
                connect_timeout=3,
                read_timeout=30,
            ),
        )

    def is_ready(self, bucket: str) -> bool:
        try:
            self._client.head_bucket(Bucket=bucket)
        except BotoCoreError, ClientError:
            return False
        return True

    def ensure_bucket(self, bucket: str) -> None:
        try:
            self._client.head_bucket(Bucket=bucket)
        except ClientError:
            self._client.create_bucket(Bucket=bucket)

    def put(self, bucket: str, key: str, content: bytes, content_type: str) -> None:
        self._client.put_object(Bucket=bucket, Key=key, Body=content, ContentType=content_type)

    def delete(self, bucket: str, key: str) -> None:
        self._client.delete_object(Bucket=bucket, Key=key)

    def get(self, bucket: str, key: str) -> bytes:
        body: bytes = self._client.get_object(Bucket=bucket, Key=key)["Body"].read()
        return body

    def presigned_get_url(self, bucket: str, key: str, ttl_s: int) -> str:
        url: str = self._client.generate_presigned_url(
            "get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=ttl_s
        )
        return url

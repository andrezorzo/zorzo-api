"""R2 through its S3-compatible API (LLD "2. Components and dependencies", DataPublisher and BackupStore;
section 1, "R2 client"; ADR 0019).

boto3 is synchronous: every call runs in a thread (`asyncio.to_thread`), so the async ports never block the
loop. The client sends only what R2's S3 API documents: no checksum trailer (`when_required`).
"""

import asyncio
import shutil
from pathlib import Path
from typing import Any

import boto3
from botocore.config import Config

# boto3 ships no types; the client is used through the few calls below.
S3Client = Any

R2_REGION = "auto"  # R2's one region name for the S3 API
CONNECT_TIMEOUT_S = 10
# A single PutObject of a dump can take a while on the VPS's uplink; a stalled read still ends.
READ_TIMEOUT_S = 120
MAX_ATTEMPTS = 3  # botocore's `standard` retry mode: the first try and two retries
# The backup store's bound on a stalled request: its attempts times (connect + read timeout) end well inside
# the backup's upload and download deadlines, so a hung transfer's worker thread ends soon after its step.
BACKUP_READ_TIMEOUT_S = 60
BACKUP_MAX_ATTEMPTS = 2
CHECKSUM_WHEN_REQUIRED = "when_required"
JSON_CONTENT_TYPE = "application/json"
MANIFEST_KEY = "manifest.json"
DATA_PREFIX = "data/"  # the publisher's folders are URL paths; the bucket's keys are the path under /data/
DUMP_CONTENT_TYPE = "application/octet-stream"


def s3_client(
    endpoint: str,
    access_key_id: str,
    secret_access_key: str,
    read_timeout_s: int = READ_TIMEOUT_S,
    max_attempts: int = MAX_ATTEMPTS,
) -> S3Client:
    """A client on R2's S3 endpoint with one access key (a token scoped to one bucket)."""
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name=R2_REGION,
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        config=Config(
            connect_timeout=CONNECT_TIMEOUT_S,
            read_timeout=read_timeout_s,
            retries={"mode": "standard", "max_attempts": max_attempts},
            request_checksum_calculation=CHECKSUM_WHEN_REQUIRED,
            response_checksum_validation=CHECKSUM_WHEN_REQUIRED,
        ),
    )


class R2DataPublisher:
    """The DataPublisher on the data bucket: `<hash>/<file>` for each file, in the order given, then
    `manifest.json`, each one PutObject. A failure raises, so the manifest is never written before its
    folder."""

    def __init__(self, client: S3Client, bucket: str) -> None:
        self.client = client
        self.bucket = bucket

    async def publish(self, folder: str, files: dict[str, bytes], manifest: bytes) -> None:
        prefix = folder.removeprefix(DATA_PREFIX)
        for name, content in files.items():
            await self._put(f"{prefix}{name}", content)
        await self._put(MANIFEST_KEY, manifest)

    async def _put(self, key: str, body: bytes) -> None:
        # No cache metadata: the edge function sets Cache-Control per key (LLD "Published data").
        await asyncio.to_thread(
            self.client.put_object, Bucket=self.bucket, Key=key, Body=body, ContentType=JSON_CONTENT_TYPE
        )


class R2BackupStore:
    """The BackupStore on the backup bucket. A dump is one PutObject, never a multipart upload: one request
    the backup token's scope covers, and a dump past R2's single-upload limit fails the backup."""

    def __init__(self, client: S3Client, bucket: str) -> None:
        self.client = client
        self.bucket = bucket

    async def put(self, key: str, path: Path) -> None:
        await asyncio.to_thread(self._put, key, path)

    def _put(self, key: str, path: Path) -> None:
        with path.open("rb") as body:
            self.client.put_object(Bucket=self.bucket, Key=key, Body=body, ContentType=DUMP_CONTENT_TYPE)

    async def keys(self, prefix: str) -> list[str]:
        return await asyncio.to_thread(self._keys, prefix)

    def _keys(self, prefix: str) -> list[str]:
        pages = self.client.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=prefix)
        return [item["Key"] for page in pages for item in page.get("Contents", [])]

    async def get(self, key: str, path: Path) -> None:
        await asyncio.to_thread(self._get, key, path)

    def _get(self, key: str, path: Path) -> None:
        found = self.client.get_object(Bucket=self.bucket, Key=key)
        with path.open("wb") as out:
            shutil.copyfileobj(found["Body"], out)

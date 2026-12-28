"""Shared test fixtures for rental_tabular unit and API tests."""

from __future__ import annotations

import pytest


class FakeGCSBlob:
    """In-memory stand-in for google.cloud.storage.Blob."""

    def __init__(self, store: dict[str, bytes], name: str):
        self._store = store
        self.name = name

    def upload_from_string(
        self, data: bytes | str, content_type: str | None = None
    ) -> None:
        raw = data.encode("utf-8") if isinstance(data, str) else bytes(data)
        self._store[self.name] = raw

    def download_as_bytes(self) -> bytes:
        if self.name not in self._store:
            from google.api_core.exceptions import NotFound

            raise NotFound(f"Blob not found: {self.name}")
        return self._store[self.name]


class FakeGCSBucket:
    """In-memory stand-in for google.cloud.storage.Bucket."""

    def __init__(self, store: dict[str, bytes]):
        self._store = store

    def blob(self, name: str) -> FakeGCSBlob:
        return FakeGCSBlob(self._store, name)


class FakeGCSClient:
    """In-memory stand-in for google.cloud.storage.Client."""

    def __init__(self):
        self._buckets: dict[str, dict[str, bytes]] = {}

    def bucket(self, name: str) -> FakeGCSBucket:
        return FakeGCSBucket(self._buckets.setdefault(name, {}))

    def list_blobs(self, bucket_name: str, prefix: str = "") -> list[FakeGCSBlob]:
        store = self._buckets.get(bucket_name, {})
        return [
            FakeGCSBlob(store, blob_name)
            for blob_name in sorted(store)
            if blob_name.startswith(prefix)
        ]


@pytest.fixture()
def fake_gcs_client() -> FakeGCSClient:
    return FakeGCSClient()

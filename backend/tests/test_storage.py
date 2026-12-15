import uuid
from urllib.parse import parse_qs, urlparse

import pytest

from app.core.settings import get_settings
from app.services.storage import Storage


@pytest.fixture
def s3_env(monkeypatch):
    for key, value in {
        "R2_ENDPOINT": "https://s3.eu-central-003.backblazeb2.com",
        "R2_ACCESS_KEY_ID": "key-id",
        "R2_SECRET_ACCESS_KEY": "secret",
        "R2_BUCKET": "bdbr-files",
        "R2_REGION": "eu-central-003",
    }.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_presigned_put_uses_the_configured_endpoint_region_and_no_checksums(s3_env):
    key = f"events/{uuid.uuid4()}/{uuid.uuid4()}"
    url = Storage().presign_put(key, "application/pdf", 1234)
    parts = urlparse(url)
    query = parse_qs(parts.query)

    assert parts.netloc == "s3.eu-central-003.backblazeb2.com"
    assert parts.path == f"/bdbr-files/{key}"  # path-style addressing
    assert "eu-central-003" in query["X-Amz-Credential"][0]
    assert "X-Amz-Signature" in query
    # Checksum params would make R2/B2 reject the browser's plain PUT
    assert not [name for name in query if "checksum" in name.lower()]
    assert "secret" not in url


def test_presigned_get_forces_a_download_with_the_original_name(s3_env):
    url = Storage().presign_get("events/a/b", "Recorregut Gòtic.pdf")
    disposition = parse_qs(urlparse(url).query)["response-content-disposition"][0]
    assert disposition.startswith("attachment;")
    assert "Recorregut%20G%C3%B2tic.pdf" in disposition


def test_endpoint_without_scheme_still_works(s3_env, monkeypatch):
    # Backblaze shows its endpoint as "s3.<region>.backblazeb2.com", with no https://
    monkeypatch.setenv("R2_ENDPOINT", "s3.eu-central-003.backblazeb2.com")
    get_settings.cache_clear()
    assert get_settings().storage_endpoint_url == "https://s3.eu-central-003.backblazeb2.com"
    url = Storage().presign_put("events/a/b", "application/pdf", 10)
    assert urlparse(url).netloc == "s3.eu-central-003.backblazeb2.com"


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("https://x.r2.cloudflarestorage.com/", "https://x.r2.cloudflarestorage.com"),
        ("  s3.example.com ", "https://s3.example.com"),
        ("http://localhost:9000", "http://localhost:9000"),
        ("", ""),
    ],
)
def test_endpoint_normalisation(monkeypatch, raw, expected):
    monkeypatch.setenv("R2_ENDPOINT", raw)
    get_settings.cache_clear()
    assert get_settings().storage_endpoint_url == expected
    get_settings.cache_clear()

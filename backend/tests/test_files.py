import uuid

import pytest

from app.models import EventFile
from tests.helpers import add_event, headers

PDF = b"%PDF-1.7 fake content"
PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 20
MB = 1024 * 1024


def presign(client, event, admin, **overrides):
    body = {
        "filename": "Recorregut.pdf",
        "content_type": "application/pdf",
        "size": len(PDF),
        **overrides,
    }
    return client.post(f"/events/{event.id}/files/presign", json=body, headers=headers(admin))


def upload_ok(client, storage, event, admin, content=PDF, **overrides):
    """Run the whole presign -> upload -> confirm flow."""
    response = presign(client, event, admin, size=len(content), **overrides)
    assert response.status_code == 201, response.text
    file_id = response.json()["file_id"]
    key = storage.presigned[-1]["key"]
    storage.put(key, content, overrides.get("content_type", "application/pdf"))
    return file_id, key


def confirm(client, event, file_id, admin):
    return client.post(f"/events/{event.id}/files/{file_id}/confirm", headers=headers(admin))


# --- permissions -----------------------------------------------------------------------------


def test_normal_user_cannot_upload_or_delete(client, member, db, storage):
    event = add_event(db)
    h = headers(member)
    body = {"filename": "a.pdf", "content_type": "application/pdf", "size": 10}
    assert client.post(f"/events/{event.id}/files/presign", json=body, headers=h).status_code == 403
    fid = uuid.uuid4()
    assert client.post(f"/events/{event.id}/files/{fid}/confirm", headers=h).status_code == 403
    assert client.delete(f"/events/{event.id}/files/{fid}", headers=h).status_code == 403


def test_files_require_login(client, db):
    event = add_event(db)
    assert client.get(f"/events/{event.id}/files/{uuid.uuid4()}/download").status_code == 401
    assert client.get("/files/rules").status_code == 401


# --- presign validation ----------------------------------------------------------------------


def test_presign_returns_signed_url_and_no_storage_secrets(client, admin, db, storage):
    event = add_event(db)
    data = presign(client, event, admin).json()
    assert data["upload_url"].startswith("https://r2.test/events/")
    assert data["headers"] == {"Content-Type": "application/pdf"}
    assert set(data) == {"file_id", "upload_url", "headers"}
    # The object key is built from ids only, never from the user's filename
    assert storage.presigned[0]["key"] == f"events/{event.id}/{data['file_id']}"


@pytest.mark.parametrize(
    "filename,content_type",
    [
        ("virus.exe", "application/octet-stream"),
        ("virus.exe", "application/pdf"),
        ("noextension", "application/pdf"),
        ("doc.pdf", "image/png"),  # MIME does not match the extension
        ("page.html", "text/html"),
    ],
)
def test_presign_rejects_disallowed_types(client, admin, db, storage, filename, content_type):
    event = add_event(db)
    response = presign(client, event, admin, filename=filename, content_type=content_type)
    assert response.status_code == 422
    assert storage.presigned == [] and db.query(EventFile).count() == 0


def test_presign_enforces_size_limit(client, admin, db):
    event = add_event(db)
    assert presign(client, event, admin, size=25 * MB).status_code == 201
    assert presign(client, event, admin, size=25 * MB + 1).status_code == 413
    assert presign(client, event, admin, size=0).status_code == 422


def test_presign_sanitizes_the_filename(client, admin, db):
    event = add_event(db)
    presign(client, event, admin, filename="../../etc/passwd\x00/Planol.pdf")
    assert db.query(EventFile).one().filename == "Planol.pdf"


def test_presign_for_missing_event_is_404(client, admin, db):
    missing = type("E", (), {"id": uuid.uuid4()})
    assert presign(client, missing, admin).status_code == 404


def test_file_rules_endpoint(client, member):
    rules = client.get("/files/rules", headers=headers(member)).json()
    assert rules["max_size_mb"] == 25
    assert {"pdf", "docx", "xlsx", "pptx", "jpg", "png", "heic"} <= set(rules["extensions"])
    assert "exe" not in rules["extensions"]


# --- confirm ---------------------------------------------------------------------------------


def test_confirm_makes_the_file_visible_to_everyone(client, admin, member, db, storage):
    event = add_event(db)
    file_id, _ = upload_ok(client, storage, event, admin)
    detail = client.get(f"/events/{event.id}", headers=headers(member)).json()
    assert detail["files"] == []  # pending files are invisible

    assert confirm(client, event, file_id, admin).status_code == 200
    detail = client.get(f"/events/{event.id}", headers=headers(member)).json()
    (file,) = detail["files"]
    assert file["filename"] == "Recorregut.pdf" and file["uploaded_by_name"] == "Admin [Cognom]"
    assert "storage_key" not in file


def test_confirm_is_idempotent(client, admin, db, storage):
    event = add_event(db)
    file_id, _ = upload_ok(client, storage, event, admin)
    assert confirm(client, event, file_id, admin).status_code == 200
    assert confirm(client, event, file_id, admin).status_code == 200


def test_confirm_without_upload_is_409(client, admin, db):
    event = add_event(db)
    file_id = presign(client, event, admin).json()["file_id"]
    assert confirm(client, event, file_id, admin).status_code == 409


def test_confirm_rejects_and_removes_wrong_size(client, admin, db, storage):
    event = add_event(db)
    response = presign(client, event, admin, size=len(PDF))
    key = storage.presigned[-1]["key"]
    storage.put(key, PDF + b"extra bytes", "application/pdf")
    assert confirm(client, event, response.json()["file_id"], admin).status_code == 422
    assert key in storage.deleted and db.query(EventFile).count() == 0


def test_confirm_rejects_content_that_is_not_the_claimed_type(client, admin, db, storage):
    event = add_event(db)
    fake_pdf = b"MZ\x90\x00 this is an executable"
    file_id, key = upload_ok(client, storage, event, admin, content=fake_pdf)
    assert confirm(client, event, file_id, admin).status_code == 422
    assert key in storage.deleted and db.query(EventFile).count() == 0


def test_confirm_accepts_real_images(client, admin, db, storage):
    event = add_event(db)
    file_id, _ = upload_ok(
        client, storage, event, admin, content=PNG, filename="foto.png", content_type="image/png"
    )
    assert confirm(client, event, file_id, admin).status_code == 200


def test_confirm_through_another_event_is_404(client, admin, db, storage):
    event, other = add_event(db), add_event(db, "Altre")
    file_id, _ = upload_ok(client, storage, event, admin)
    assert confirm(client, other, file_id, admin).status_code == 404


# --- download / delete -----------------------------------------------------------------------


def test_any_member_gets_a_download_url_for_ready_files_only(client, admin, member, db, storage):
    event = add_event(db)
    file_id, key = upload_ok(client, storage, event, admin)
    url = f"/events/{event.id}/files/{file_id}/download"
    assert client.get(url, headers=headers(member)).status_code == 404  # still pending
    confirm(client, event, file_id, admin)
    response = client.get(url, headers=headers(member))
    assert response.status_code == 200
    assert response.json()["url"].startswith(f"https://r2.test/{key}?signed=get")


def test_admin_deletes_file_and_object(client, admin, db, storage):
    event = add_event(db)
    file_id, key = upload_ok(client, storage, event, admin)
    confirm(client, event, file_id, admin)
    url = f"/events/{event.id}/files/{file_id}"
    assert client.delete(url, headers=headers(admin)).status_code == 204
    assert key in storage.deleted and db.query(EventFile).count() == 0


def test_deleting_an_event_removes_its_objects(client, admin, db, storage):
    event = add_event(db)
    file_id, key = upload_ok(client, storage, event, admin)
    confirm(client, event, file_id, admin)
    assert client.delete(f"/events/{event.id}", headers=headers(admin)).status_code == 204
    assert key in storage.deleted and db.query(EventFile).count() == 0

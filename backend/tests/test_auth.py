import time
import uuid

import jwt
from cryptography.hazmat.primitives.asymmetric import ec

from tests.helpers import ISSUER, add_profile, headers, make_token


def test_no_token_is_401(client):
    assert client.get("/me").status_code == 401


def test_garbage_token_is_401(client):
    response = client.get("/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert response.status_code == 401


def test_valid_token_is_accepted(client, member):
    response = client.get("/me", headers=headers(member))
    assert response.status_code == 200
    assert response.json()["email"] == member.email


def test_expired_token_is_401(client, member):
    assert client.get("/me", headers=headers(member, exp_delta=-10)).status_code == 401


def test_wrong_audience_is_401(client, member):
    assert client.get("/me", headers=headers(member, aud="anon")).status_code == 401


def test_wrong_issuer_is_401(client, member):
    assert client.get("/me", headers=headers(member, iss="https://evil/auth/v1")).status_code == 401


def test_token_signed_with_another_key_is_401(client, member):
    other = ec.generate_private_key(ec.SECP256R1())
    assert client.get("/me", headers=headers(member, key=other)).status_code == 401


def test_symmetric_token_is_rejected(client, member):
    now = int(time.time())
    forged = jwt.encode(
        {"sub": str(member.id), "aud": "authenticated", "iss": ISSUER, "exp": now + 60},
        "x" * 32,
        algorithm="HS256",
    )
    response = client.get("/me", headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401


def test_inactive_user_is_403(client, db):
    gone = add_profile(db, "Baixa", is_active=False)
    assert client.get("/me", headers=headers(gone)).status_code == 403


def test_valid_token_without_profile_is_403(client):
    stranger = make_token(uuid.uuid4())
    response = client.get("/me", headers={"Authorization": f"Bearer {stranger}"})
    assert response.status_code == 403


def test_role_comes_from_database_not_token(client, member):
    response = client.get(
        "/users", headers=headers(member, app_metadata={"role": "admin"}, role="admin")
    )
    assert response.status_code == 403

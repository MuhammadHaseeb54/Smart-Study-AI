from datetime import timedelta
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User


def test_password_hashing_uses_argon2() -> None:
    hashed = hash_password("StrongPass123")
    assert hashed.startswith("$argon2")
    assert verify_password("StrongPass123", hashed) is True
    assert verify_password("WrongPass123", hashed) is False


def test_student_registration_and_duplicate_email_prevention(
    client: TestClient, db_session: Session
) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Amina Tariq",
            "email": "amina@example.com",
            "password": "StrongPassword123",
        },
        headers={"X-Client-Type": "mobile"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["email"] == "amina@example.com"
    assert data["user"]["role"] == "student"
    assert data["user"]["onboarding_completed"] is False
    assert "password_hash" not in data["user"]
    assert data["access_token"]
    assert data["refresh_token"]

    # Verify stored password is hashed with Argon2
    db_user = db_session.scalar(select(User).where(User.email == "amina@example.com"))
    assert db_user is not None
    assert db_user.password_hash != "StrongPassword123"
    assert db_user.password_hash.startswith("$argon2")

    # Duplicate email prevented (case-insensitive)
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Another Amina",
            "email": "AMINA@example.com",
            "password": "StrongPassword123",
        },
    )
    assert dup.status_code == 409


def test_web_cookie_login_and_invalid_credentials(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Bilal Ahmed",
            "email": "bilal@example.com",
            "password": "StrongPassword123",
        },
        headers={"X-Client-Type": "web"},
    )

    # Wrong password
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "bilal@example.com", "password": "WrongPassword1"},
        headers={"X-Client-Type": "web"},
    )
    assert bad.status_code == 401

    # Valid login sets HttpOnly cookies and omits tokens from JSON for web clients
    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "bilal@example.com", "password": "StrongPassword123", "remember_me": True},
        headers={"X-Client-Type": "web"},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["token_type"] == "cookie"
    assert body["access_token"] is None
    assert body["refresh_token"] is None
    assert "smartstudy_access_token" in ok.cookies

    # /me succeeds using HttpOnly cookie
    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "bilal@example.com"


def test_jwt_validation_rejects_expired_and_invalid_tokens(
    client: TestClient, db_session: Session
) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Zainab Noor",
            "email": "zainab@example.com",
            "password": "StrongPassword123",
        },
    )
    user_id = uuid.UUID(reg.json()["user"]["id"])

    # Clear cookies from registration so we only test Bearer header
    client.cookies.clear()

    # Invalid token
    resp_invalid = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert resp_invalid.status_code == 401

    # Expired token
    expired_token, _ = create_access_token(
        user_id, "student", expires_delta=timedelta(seconds=-10)
    )
    resp_expired = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert resp_expired.status_code == 401


def test_refresh_token_rotation_and_reuse_revocation(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Hamza Ali",
            "email": "hamza@example.com",
            "password": "StrongPassword123",
        },
        headers={"X-Client-Type": "mobile"},
    )
    first_refresh = reg.json()["refresh_token"]
    client.cookies.clear()

    # Rotate refresh token
    rotated = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_refresh},
        headers={"X-Client-Type": "mobile"},
    )
    assert rotated.status_code == 200
    second_refresh = rotated.json()["refresh_token"]
    assert second_refresh != first_refresh

    # Replaying old (already rotated) refresh token fails AND revokes the whole token family
    replay = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_refresh},
        headers={"X-Client-Type": "mobile"},
    )
    assert replay.status_code == 401

    # Now even the second refresh token in that compromised family must be rejected
    compromised = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": second_refresh},
        headers={"X-Client-Type": "mobile"},
    )
    assert compromised.status_code == 401


def test_forgot_and_reset_password_flow(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Sara Khan",
            "email": "sara@example.com",
            "password": "OldPassword123",
        },
    )
    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "sara@example.com"})
    assert forgot.status_code == 200
    token = forgot.json()["dev_reset_token"]
    assert token

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "NewPassword456"},
    )
    assert reset.status_code == 200

    # Old password fails, new password succeeds
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "sara@example.com", "password": "OldPassword123"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "sara@example.com", "password": "NewPassword456"},
    )
    assert new_login.status_code == 200

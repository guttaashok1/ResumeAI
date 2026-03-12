"""Integration tests for auth routes."""
import pytest


class TestRegister:
    def test_register_new_user(self, client, db):
        response = client.post("/api/auth/register", json={
            "email": "newuser@example.com",
            "password": "NewPassword123",
            "full_name": "New User",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["full_name"] == "New User"
        assert data["subscription_tier"] == "free"
        assert data["email_verified"] is False

    def test_register_duplicate_email(self, client, test_user):
        response = client.post("/api/auth/register", json={
            "email": "test@example.com",
            "password": "AnotherPass123",
            "full_name": "Another User",
        })
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"]

    def test_register_invalid_email(self, client):
        response = client.post("/api/auth/register", json={
            "email": "not-an-email",
            "password": "Password123",
            "full_name": "User",
        })
        assert response.status_code == 422

    def test_register_short_password(self, client):
        response = client.post("/api/auth/register", json={
            "email": "user2@example.com",
            "password": "short",
            "full_name": "User",
        })
        assert response.status_code == 422


class TestLogin:
    def test_login_success(self, client, test_user):
        response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "TestPassword123",
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, client, test_user):
        response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "WrongPassword",
        })
        assert response.status_code == 401

    def test_login_nonexistent_email(self, client):
        response = client.post("/api/auth/login", json={
            "email": "nobody@example.com",
            "password": "Password123",
        })
        assert response.status_code == 401


class TestGetMe:
    def test_get_me_authenticated(self, client, auth_headers, test_user):
        response = client.get("/api/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"

    def test_get_me_unauthenticated(self, client):
        response = client.get("/api/auth/me")
        assert response.status_code in (401, 403)

    def test_get_me_invalid_token(self, client):
        response = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid_token"})
        assert response.status_code == 401


class TestEmailVerification:
    def test_verify_email_with_valid_token(self, client, db):
        # Register a new user
        reg_response = client.post("/api/auth/register", json={
            "email": "verify@example.com",
            "password": "Password123",
            "full_name": "Verify User",
        })
        assert reg_response.status_code == 201

        # Get the token from DB
        from app.models.user import User
        user = db.query(User).filter(User.email == "verify@example.com").first()
        assert user is not None
        token = user.email_verification_token

        # Verify
        response = client.post("/api/auth/verify-email", json={"token": token})
        assert response.status_code == 200

        # Refresh user from DB
        db.refresh(user)
        assert user.email_verified is True

    def test_verify_email_invalid_token(self, client):
        response = client.post("/api/auth/verify-email", json={"token": "invalid-token-xyz"})
        assert response.status_code == 400

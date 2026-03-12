"""Unit tests for auth utilities."""
import pytest
from app.utils.auth import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_token,
)


class TestPasswordHashing:
    def test_hash_password_returns_string(self):
        hashed = hash_password("MyPassword123")
        assert isinstance(hashed, str)
        assert len(hashed) > 20

    def test_hash_is_not_plain_text(self):
        hashed = hash_password("MyPassword123")
        assert hashed != "MyPassword123"

    def test_verify_correct_password(self):
        hashed = hash_password("CorrectPassword")
        assert verify_password("CorrectPassword", hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("CorrectPassword")
        assert verify_password("WrongPassword", hashed) is False

    def test_same_password_different_hashes(self):
        hash1 = hash_password("SamePassword")
        hash2 = hash_password("SamePassword")
        assert hash1 != hash2  # bcrypt uses random salt


class TestJwtTokens:
    def test_create_access_token_returns_string(self):
        token = create_access_token("user-123")
        assert isinstance(token, str)
        assert len(token) > 20

    def test_decode_access_token(self):
        token = create_access_token("user-456")
        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "user-456"
        assert payload["type"] == "access"

    def test_create_refresh_token(self):
        token = create_refresh_token("user-789")
        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "user-789"
        assert payload["type"] == "refresh"

    def test_invalid_token_returns_none(self):
        payload = decode_token("not.a.valid.token")
        assert payload is None

    def test_tampered_token_returns_none(self):
        token = create_access_token("user-123")
        tampered = token[:-5] + "XXXXX"
        payload = decode_token(tampered)
        assert payload is None

    def test_access_and_refresh_tokens_differ(self):
        access = create_access_token("user-123")
        refresh = create_refresh_token("user-123")
        assert access != refresh


class TestGenerateToken:
    def test_generate_token_is_string(self):
        token = generate_token()
        assert isinstance(token, str)

    def test_generate_token_is_unique(self):
        tokens = {generate_token() for _ in range(100)}
        assert len(tokens) == 100  # All unique

    def test_generate_token_has_no_hyphens(self):
        token = generate_token()
        assert "-" not in token

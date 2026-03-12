"""Unit tests for Pydantic schema validation."""
import pytest
from pydantic import ValidationError

from app.schemas.auth import RegisterRequest, LoginRequest
from app.schemas.optimize import OptimizeRequest


class TestRegisterSchema:
    def test_valid_registration(self):
        req = RegisterRequest(
            email="valid@example.com",
            password="StrongPass123",
            full_name="John Doe",
        )
        assert req.email == "valid@example.com"

    def test_invalid_email_raises(self):
        with pytest.raises(ValidationError):
            RegisterRequest(email="not-an-email", password="Pass123!", full_name="John")

    def test_short_password_raises(self):
        with pytest.raises(ValidationError):
            RegisterRequest(email="valid@example.com", password="short", full_name="John")

    def test_empty_name_raises(self):
        with pytest.raises(ValidationError):
            RegisterRequest(email="valid@example.com", password="StrongPass123", full_name="")


class TestLoginSchema:
    def test_valid_login(self):
        req = LoginRequest(email="user@example.com", password="anypassword")
        assert req.email == "user@example.com"

    def test_invalid_email_raises(self):
        with pytest.raises(ValidationError):
            LoginRequest(email="bad-email", password="password")


class TestOptimizeSchema:
    def test_valid_optimize_request(self):
        req = OptimizeRequest(
            resume_id="some-uuid",
            target_roles=["Software Engineer"],
            intensity="balanced",
        )
        assert req.intensity == "balanced"
        assert req.sections_to_optimize == ["summary", "experience", "skills"]

    def test_empty_roles_raises(self):
        with pytest.raises(ValidationError):
            OptimizeRequest(resume_id="some-uuid", target_roles=[])

    def test_invalid_intensity_raises(self):
        with pytest.raises(ValidationError):
            OptimizeRequest(
                resume_id="some-uuid",
                target_roles=["Engineer"],
                intensity="extreme",
            )

    def test_defaults_applied(self):
        req = OptimizeRequest(resume_id="some-uuid", target_roles=["Engineer"])
        assert req.intensity == "balanced"
        assert "full-time" in req.job_types
        assert "mid" in req.seniority_levels

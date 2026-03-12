"""Integration tests for optimization routes."""
import pytest


@pytest.fixture
def uploaded_resume(client, auth_headers):
    """Upload a resume and return its ID."""
    response = client.post(
        "/api/resumes/paste",
        headers=auth_headers,
        json={"text": "John Doe\nSoftware Engineer\nPython, FastAPI, 5 years experience"},
    )
    assert response.status_code == 200
    return response.json()["resume_id"]


class TestStartOptimization:
    def test_start_optimization_success(self, client, auth_headers, uploaded_resume):
        response = client.post(
            "/api/optimize",
            headers=auth_headers,
            json={
                "resume_id": uploaded_resume,
                "target_roles": ["Software Engineer"],
                "intensity": "balanced",
            },
        )
        assert response.status_code == 202
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "pending"

    def test_start_optimization_requires_auth(self, client, uploaded_resume):
        response = client.post(
            "/api/optimize",
            json={
                "resume_id": uploaded_resume,
                "target_roles": ["Engineer"],
            },
        )
        assert response.status_code in (401, 403)

    def test_start_optimization_nonexistent_resume(self, client, auth_headers):
        response = client.post(
            "/api/optimize",
            headers=auth_headers,
            json={
                "resume_id": "nonexistent-resume-id",
                "target_roles": ["Engineer"],
            },
        )
        assert response.status_code == 404

    def test_free_tier_limit_enforced(self, client, auth_headers, uploaded_resume, db, test_user):
        # Max out free tier
        test_user.optimizations_this_month = 3
        db.commit()

        response = client.post(
            "/api/optimize",
            headers=auth_headers,
            json={
                "resume_id": uploaded_resume,
                "target_roles": ["Engineer"],
            },
        )
        assert response.status_code in (401, 403)
        detail = response.json()["detail"]
        assert detail["upgrade_required"] is True

        # Reset
        test_user.optimizations_this_month = 0
        db.commit()


class TestGetOptimizationStatus:
    def test_get_status_of_existing_job(self, client, auth_headers, uploaded_resume, db):
        # Create job
        create_response = client.post(
            "/api/optimize",
            headers=auth_headers,
            json={
                "resume_id": uploaded_resume,
                "target_roles": ["Backend Developer"],
            },
        )
        job_id = create_response.json()["job_id"]

        # Get status
        response = client.get(f"/api/optimize/{job_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["job_id"] == job_id
        assert data["status"] in ("pending", "processing", "completed", "failed")

    def test_get_status_nonexistent_job(self, client, auth_headers):
        response = client.get("/api/optimize/nonexistent-job-id", headers=auth_headers)
        assert response.status_code == 404


class TestHistory:
    def test_get_history_returns_list(self, client, auth_headers):
        response = client.get("/api/history", headers=auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_get_history_requires_auth(self, client):
        response = client.get("/api/history")
        assert response.status_code in (401, 403)

    def test_history_contains_created_jobs(self, client, auth_headers, uploaded_resume):
        # Create a job
        client.post(
            "/api/optimize",
            headers=auth_headers,
            json={
                "resume_id": uploaded_resume,
                "target_roles": ["Product Manager"],
            },
        )

        response = client.get("/api/history", headers=auth_headers)
        assert response.status_code == 200
        history = response.json()
        assert len(history) >= 1
        assert any(item["target_roles"] == ["Product Manager"] for item in history)

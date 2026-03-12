"""Integration tests for resume upload routes."""
import io
import pytest


class TestResumeUpload:
    def test_upload_txt_resume(self, client, auth_headers):
        resume_text = b"John Doe\nSoftware Engineer\nPython, FastAPI, PostgreSQL\n5 years experience"
        response = client.post(
            "/api/resumes/upload",
            headers=auth_headers,
            files={"file": ("resume.txt", io.BytesIO(resume_text), "text/plain")},
        )
        assert response.status_code == 200
        data = response.json()
        assert "resume_id" in data
        assert data["file_type"] == "txt"
        assert data["character_count"] > 0
        assert "John Doe" in data["text_preview"]

    def test_upload_requires_auth(self, client):
        resume_text = b"Some resume content"
        response = client.post(
            "/api/resumes/upload",
            files={"file": ("resume.txt", io.BytesIO(resume_text), "text/plain")},
        )
        assert response.status_code in (401, 403)

    def test_upload_unsupported_format(self, client, auth_headers):
        response = client.post(
            "/api/resumes/upload",
            headers=auth_headers,
            files={"file": ("resume.exe", io.BytesIO(b"binary"), "application/octet-stream")},
        )
        assert response.status_code == 400
        assert "not supported" in response.json()["detail"]

    def test_upload_docx_resume(self, client, auth_headers):
        try:
            from docx import Document
            doc = Document()
            doc.add_paragraph("Jane Smith")
            doc.add_paragraph("Data Scientist with Python, pandas, scikit-learn expertise")
            buf = io.BytesIO()
            doc.save(buf)
            docx_bytes = buf.getvalue()

            response = client.post(
                "/api/resumes/upload",
                headers=auth_headers,
                files={"file": ("resume.docx", io.BytesIO(docx_bytes),
                       "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            )
            assert response.status_code == 200
            data = response.json()
            assert data["file_type"] == "docx"
        except ImportError:
            pytest.skip("python-docx not installed")


class TestResumePaste:
    def test_paste_resume_text(self, client, auth_headers):
        response = client.post(
            "/api/resumes/paste",
            headers=auth_headers,
            json={"text": "John Doe\nSoftware Engineer\n5 years of Python experience"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "resume_id" in data
        assert data["file_type"] == "txt"
        assert data["character_count"] > 0

    def test_paste_empty_text_fails(self, client, auth_headers):
        response = client.post(
            "/api/resumes/paste",
            headers=auth_headers,
            json={"text": "   "},
        )
        assert response.status_code == 400

    def test_paste_requires_auth(self, client):
        response = client.post(
            "/api/resumes/paste",
            json={"text": "Some resume text"},
        )
        assert response.status_code in (401, 403)


class TestGetResume:
    def test_get_resume_by_id(self, client, auth_headers):
        # Upload first
        upload_response = client.post(
            "/api/resumes/paste",
            headers=auth_headers,
            json={"text": "Test resume content for retrieval"},
        )
        resume_id = upload_response.json()["resume_id"]

        # Retrieve
        response = client.get(f"/api/resumes/{resume_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == resume_id

    def test_get_nonexistent_resume(self, client, auth_headers):
        response = client.get("/api/resumes/nonexistent-id", headers=auth_headers)
        assert response.status_code == 404

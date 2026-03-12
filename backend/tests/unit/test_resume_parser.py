"""Unit tests for resume text extraction."""
import io
import pytest
from app.utils.resume_parser import extract_text, extract_text_from_docx


class TestExtractText:
    def test_txt_extraction(self):
        text_bytes = b"John Doe\nSoftware Engineer\nPython, FastAPI, PostgreSQL"
        text, file_type = extract_text(text_bytes, "resume.txt")
        assert file_type == "txt"
        assert "John Doe" in text
        assert "Python" in text

    def test_unknown_extension_treated_as_txt(self):
        text_bytes = b"Some text content"
        text, file_type = extract_text(text_bytes, "resume.rtf")
        assert file_type == "txt"
        assert "Some text content" in text

    def test_pdf_file_type_detected(self):
        # Minimal fake PDF — won't parse correctly but should return pdf type
        _, file_type = extract_text(b"%PDF-1.4", "my_resume.pdf")
        assert file_type == "pdf"

    def test_docx_file_type_detected(self):
        _, file_type = extract_text(b"PK", "my_resume.docx")
        assert file_type == "docx"

    def test_utf8_text_extraction(self):
        text = "Résumé with unicode: café, naïve"
        text_bytes = text.encode("utf-8")
        extracted, _ = extract_text(text_bytes, "resume.txt")
        assert "naïve" in extracted

    def test_empty_bytes_returns_empty_string(self):
        text, file_type = extract_text(b"", "resume.txt")
        assert text == ""

    def test_docx_extraction_with_real_docx(self):
        """Test DOCX extraction with a minimal valid DOCX file."""
        try:
            from docx import Document
            import io as _io
            doc = Document()
            doc.add_paragraph("Test User")
            doc.add_paragraph("Software Engineer with Python experience")
            buf = _io.BytesIO()
            doc.save(buf)
            docx_bytes = buf.getvalue()

            text, file_type = extract_text(docx_bytes, "test.docx")
            assert file_type == "docx"
            assert "Test User" in text
            assert "Python" in text
        except ImportError:
            pytest.skip("python-docx not installed")

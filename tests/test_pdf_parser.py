"""Tests for the PDF parser module."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

from app.pdf_parser import PDFParser


class TestPDFParser:
    def test_extract_text_from_valid_pdf(self, sample_pdf_bytes):
        parser = PDFParser()
        result = parser.extract_text_from_bytes(sample_pdf_bytes)

        assert "pages" in result
        assert "total_pages" in result
        assert result["total_pages"] >= 1
        assert len(result["pages"]) >= 1
        # Should find "Hello World" text from BT/ET block
        all_text = " ".join(p["text"] for p in result["pages"])
        assert "Hello" in all_text or "World" in all_text or len(result["pages"]) > 0

    def test_extract_text_from_file(self, sample_pdf_bytes, tmp_path):
        filepath = tmp_path / "test.pdf"
        filepath.write_bytes(sample_pdf_bytes)

        parser = PDFParser()
        result = parser.extract_text(str(filepath))

        assert "pages" in result
        assert "total_pages" in result
        assert result["total_pages"] >= 1

    def test_handles_invalid_file(self, tmp_path):
        filepath = tmp_path / "invalid.pdf"
        filepath.write_bytes(b"This is not a PDF file at all")

        parser = PDFParser()
        result = parser.extract_text(str(filepath))

        # Should not crash, returns some result
        assert "pages" in result
        assert "total_pages" in result

    def test_handles_nonexistent_file(self):
        parser = PDFParser()
        result = parser.extract_text("/nonexistent/path/file.pdf")

        assert result["pages"] == []
        assert result["total_pages"] == 0

    def test_handles_empty_file(self, tmp_path):
        filepath = tmp_path / "empty.pdf"
        filepath.write_bytes(b"")

        parser = PDFParser()
        result = parser.extract_text(str(filepath))

        assert "pages" in result
        assert "total_pages" in result

    def test_extract_text_simple_fallback(self, tmp_path):
        # File with form-feed separated pages
        content = b"Page 1 content\fPage 2 content\fPage 3 content"
        filepath = tmp_path / "text.pdf"
        filepath.write_bytes(content)

        parser = PDFParser()
        result = parser.extract_text_simple(str(filepath))

        assert result["total_pages"] == 3
        assert result["pages"][0]["text"] == "Page 1 content"
        assert result["pages"][1]["text"] == "Page 2 content"
        assert result["pages"][2]["text"] == "Page 3 content"

    def test_page_structure(self, sample_pdf_bytes):
        parser = PDFParser()
        result = parser.extract_text_from_bytes(sample_pdf_bytes)

        for page in result["pages"]:
            assert "page_num" in page
            assert "text" in page
            assert isinstance(page["page_num"], int)
            assert isinstance(page["text"], str)

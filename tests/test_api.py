"""Tests for the API handler module."""

import io
import json
import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

from app.utils import (
    parse_multipart_body,
    parse_json_body,
    send_json,
    send_error,
    hash_password,
    verify_password,
    generate_id,
)
from app import database as db
from app.database import _local


class TestUtils:
    def test_hash_and_verify_password(self):
        password = "secret123"
        hashed = hash_password(password)
        assert ":" in hashed
        assert verify_password(password, hashed) is True
        assert verify_password("wrong", hashed) is False

    def test_verify_password_invalid_hash(self):
        assert verify_password("pass", "invalid") is False
        assert verify_password("pass", "") is False

    def test_generate_id(self):
        id1 = generate_id()
        id2 = generate_id()
        assert id1 != id2
        assert len(id1) == 36  # UUID4 format

    def test_parse_multipart_body(self):
        boundary = "----boundary123"
        body = (
            f"------boundary123\r\n"
            f"Content-Disposition: form-data; name=\"title\"\r\n\r\n"
            f"My Title\r\n"
            f"------boundary123\r\n"
            f"Content-Disposition: form-data; name=\"file\"; filename=\"test.pdf\"\r\n"
            f"Content-Type: application/pdf\r\n\r\n"
            f"PDF CONTENT\r\n"
            f"------boundary123--\r\n"
        ).encode("utf-8")

        result = parse_multipart_body(body, boundary)
        assert result["fields"]["title"] == "My Title"
        assert len(result["files"]) == 1
        assert result["files"][0]["filename"] == "test.pdf"
        assert result["files"][0]["data"] == b"PDF CONTENT"

    def test_parse_multipart_body_empty(self):
        result = parse_multipart_body(b"", "boundary")
        assert result["fields"] == {}
        assert result["files"] == []

    def test_send_json(self):
        handler = MagicMock()
        handler.wfile = io.BytesIO()

        send_json(handler, {"status": "ok"}, 200)

        handler.send_response.assert_called_with(200)
        written = handler.wfile.getvalue()
        data = json.loads(written.decode("utf-8"))
        assert data["status"] == "ok"

    def test_send_error(self):
        handler = MagicMock()
        handler.wfile = io.BytesIO()

        send_error(handler, "Something went wrong", 400)

        handler.send_response.assert_called_with(400)
        written = handler.wfile.getvalue()
        data = json.loads(written.decode("utf-8"))
        assert data["error"] == "Something went wrong"

    def test_parse_json_body(self):
        handler = MagicMock()
        handler.headers = {"Content-Length": "20"}
        handler.rfile = io.BytesIO(b'{"name": "test"}    ')

        result = parse_json_body(handler)
        assert result["name"] == "test"

    def test_parse_json_body_empty(self):
        handler = MagicMock()
        handler.headers = {"Content-Length": "0"}
        handler.rfile = io.BytesIO(b"")

        result = parse_json_body(handler)
        assert result == {}

    def test_parse_json_body_invalid(self):
        handler = MagicMock()
        handler.headers = {"Content-Length": "11"}
        handler.rfile = io.BytesIO(b"not json!!!")

        result = parse_json_body(handler)
        assert result == {}


class TestAPIRouting:
    """Test API handler routing logic."""

    def setup_method(self):
        """Set up a fresh database for each test."""
        if hasattr(_local, "connection") and _local.connection is not None:
            _local.connection.close()
            _local.connection = None
        db.init_db(":memory:")

    def teardown_method(self):
        if hasattr(_local, "connection") and _local.connection is not None:
            _local.connection.close()
            _local.connection = None

    def test_advisor_register_and_login(self):
        """Test advisor registration creates valid record."""
        advisor_id = db.create_advisor("Dr. Test", "test@uni.edu", hash_password("pass123"))
        assert advisor_id > 0

        advisor = db.get_advisor_by_email("test@uni.edu")
        assert advisor["name"] == "Dr. Test"
        assert verify_password("pass123", advisor["password_hash"]) is True

    def test_student_crud_via_db(self):
        """Test student CRUD operations that API endpoints use."""
        advisor_id = db.create_advisor("Dr. Test", "test@uni.edu", hash_password("pass"))
        student_id = db.create_student("Student A", "a@uni.edu", advisor_id)

        students = db.get_students_by_advisor(advisor_id)
        assert len(students) == 1
        assert students[0]["name"] == "Student A"

    def test_submission_workflow(self):
        """Test the full submission workflow."""
        advisor_id = db.create_advisor("Dr. Test", "test@uni.edu", hash_password("pass"))
        student_id = db.create_student("Student A", "a@uni.edu", advisor_id)
        std_id = db.create_standard(advisor_id, "Guide", "guide.pdf", "standard content")

        sub_id = db.create_submission(student_id, std_id, "thesis.pdf", "/tmp/thesis.pdf", 1)
        assert db.get_submission_by_id(sub_id)["status"] == "pending"

        db.update_submission_status(sub_id, "needs_revision")
        assert db.get_submission_by_id(sub_id)["status"] == "needs_revision"

        db.update_submission_status(sub_id, "approved")
        assert db.get_submission_by_id(sub_id)["status"] == "approved"

    def test_review_creation(self):
        """Test review record creation."""
        advisor_id = db.create_advisor("Dr. Test", "test@uni.edu", hash_password("pass"))
        student_id = db.create_student("Student A", "a@uni.edu", advisor_id)
        std_id = db.create_standard(advisor_id, "Guide", "guide.pdf", "content")
        sub_id = db.create_submission(student_id, std_id, "thesis.pdf", "/tmp/thesis.pdf", 1)

        issues = json.dumps([{"page": 1, "category": "format", "description": "bad margins"}])
        review_id = db.create_review(sub_id, issues, 1, "needs_revision")

        reviews = db.get_reviews_by_submission(sub_id)
        assert len(reviews) == 1
        assert reviews[0]["issue_count"] == 1

"""Tests for the database layer."""

import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

from app import database as db


class TestAdvisors:
    def test_create_advisor(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        assert advisor_id is not None
        assert advisor_id > 0

    def test_get_advisor_by_email(self, tmp_database):
        db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        advisor = db.get_advisor_by_email("smith@uni.edu")
        assert advisor is not None
        assert advisor["name"] == "Dr. Smith"
        assert advisor["email"] == "smith@uni.edu"
        assert advisor["password_hash"] == "hash123"

    def test_get_advisor_by_email_not_found(self, tmp_database):
        result = db.get_advisor_by_email("nobody@uni.edu")
        assert result is None

    def test_get_advisor_by_id(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        advisor = db.get_advisor_by_id(advisor_id)
        assert advisor is not None
        assert advisor["name"] == "Dr. Smith"

    def test_duplicate_email_raises(self, tmp_database):
        db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        import sqlite3
        try:
            db.create_advisor("Another", "smith@uni.edu", "hash456")
            assert False, "Should have raised"
        except sqlite3.IntegrityError:
            pass


class TestStudents:
    def test_create_student(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        student_id = db.create_student("Alice", "alice@uni.edu", advisor_id)
        assert student_id is not None
        assert student_id > 0

    def test_get_students_by_advisor(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        db.create_student("Alice", "alice@uni.edu", advisor_id)
        db.create_student("Bob", "bob@uni.edu", advisor_id)

        students = db.get_students_by_advisor(advisor_id)
        assert len(students) == 2
        names = [s["name"] for s in students]
        assert "Alice" in names
        assert "Bob" in names

    def test_get_students_empty(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        students = db.get_students_by_advisor(advisor_id)
        assert students == []

    def test_get_student_by_id(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        student_id = db.create_student("Alice", "alice@uni.edu", advisor_id)
        student = db.get_student_by_id(student_id)
        assert student["name"] == "Alice"


class TestStandards:
    def test_create_standard(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        std_id = db.create_standard(advisor_id, "Format Guide", "guide.pdf", "content")
        assert std_id is not None
        assert std_id > 0

    def test_get_standards_by_advisor(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        db.create_standard(advisor_id, "Format Guide", "guide.pdf", "content1")
        db.create_standard(advisor_id, "Citation Rules", "cite.pdf", "content2")

        standards = db.get_standards_by_advisor(advisor_id)
        assert len(standards) == 2

    def test_get_standard_by_id(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        std_id = db.create_standard(advisor_id, "Format Guide", "guide.pdf", "text content")
        standard = db.get_standard_by_id(std_id)
        assert standard["title"] == "Format Guide"
        assert standard["content"] == "text content"


class TestSubmissions:
    def test_create_submission(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        student_id = db.create_student("Alice", "alice@uni.edu", advisor_id)
        std_id = db.create_standard(advisor_id, "Guide", "guide.pdf", "content")

        sub_id = db.create_submission(student_id, std_id, "thesis.pdf", "/path/thesis.pdf", 1)
        assert sub_id is not None

    def test_get_submissions_by_student(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        student_id = db.create_student("Alice", "alice@uni.edu", advisor_id)
        std_id = db.create_standard(advisor_id, "Guide", "guide.pdf", "content")

        db.create_submission(student_id, std_id, "v1.pdf", "/path/v1.pdf", 1)
        db.create_submission(student_id, std_id, "v2.pdf", "/path/v2.pdf", 2)

        subs = db.get_submissions_by_student(student_id)
        assert len(subs) == 2

    def test_get_submission_by_id(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        student_id = db.create_student("Alice", "alice@uni.edu", advisor_id)
        std_id = db.create_standard(advisor_id, "Guide", "guide.pdf", "content")

        sub_id = db.create_submission(student_id, std_id, "thesis.pdf", "/path/thesis.pdf", 1)
        sub = db.get_submission_by_id(sub_id)
        assert sub["filename"] == "thesis.pdf"
        assert sub["status"] == "pending"

    def test_update_submission_status(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        student_id = db.create_student("Alice", "alice@uni.edu", advisor_id)
        std_id = db.create_standard(advisor_id, "Guide", "guide.pdf", "content")

        sub_id = db.create_submission(student_id, std_id, "thesis.pdf", "/path/thesis.pdf", 1)
        db.update_submission_status(sub_id, "needs_revision")

        sub = db.get_submission_by_id(sub_id)
        assert sub["status"] == "needs_revision"


class TestReviews:
    def test_create_review(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        student_id = db.create_student("Alice", "alice@uni.edu", advisor_id)
        std_id = db.create_standard(advisor_id, "Guide", "guide.pdf", "content")
        sub_id = db.create_submission(student_id, std_id, "thesis.pdf", "/path/thesis.pdf", 1)

        issues = json.dumps([{"page": 1, "category": "format", "description": "test"}])
        review_id = db.create_review(sub_id, issues, 1, "needs_revision")
        assert review_id is not None

    def test_get_reviews_by_submission(self, tmp_database):
        advisor_id = db.create_advisor("Dr. Smith", "smith@uni.edu", "hash123")
        student_id = db.create_student("Alice", "alice@uni.edu", advisor_id)
        std_id = db.create_standard(advisor_id, "Guide", "guide.pdf", "content")
        sub_id = db.create_submission(student_id, std_id, "thesis.pdf", "/path/thesis.pdf", 1)

        issues = json.dumps([{"page": 1, "category": "format", "description": "test"}])
        db.create_review(sub_id, issues, 1, "needs_revision")
        db.create_review(sub_id, "[]", 0, "passed")

        reviews = db.get_reviews_by_submission(sub_id)
        assert len(reviews) == 2

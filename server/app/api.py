"""HTTP API request handler for the Thesis Review System."""

import json
import os
import re
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from . import database as db
from .analyzer import MockAnalyzer, ThesisAnalyzer
from .config import config
from .email_service import EmailService
from .pdf_parser import PDFParser
from .utils import (
    hash_password,
    verify_password,
    generate_id,
    parse_json_body,
    parse_multipart_form,
    send_json,
    send_error,
)

# Endpoints that do not require token authentication
_PUBLIC_PATHS = {
    "/api/advisor/register",
    "/api/advisor/login",
    "/api/submissions/upload",
}


class APIHandler(BaseHTTPRequestHandler):
    """HTTP request handler with REST API routing."""

    def log_message(self, format, *args):
        """Suppress default logging."""
        pass

    def _authenticate(self):
        """Validate the Authorization Bearer token.

        Returns:
            The advisor_id if valid, or None (after sending 401) if invalid.
        """
        auth_header = self.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            send_error(self, "Authorization required", 401)
            return None
        token = auth_header[7:]
        session = db.get_session(token)
        if not session:
            send_error(self, "Invalid or expired token", 401)
            return None
        return session["advisor_id"]

    def _is_public_path(self, path):
        """Check if a request path is publicly accessible (no auth needed)."""
        if path in _PUBLIC_PATHS:
            return True
        # Student submission upload is public (shared link)
        return False

    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods",
                         "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers",
                         "Content-Type, Authorization")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        """Handle GET requests."""
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        # Authenticate protected endpoints
        if not self._is_public_path(path):
            advisor_id = self._authenticate()
            if advisor_id is None:
                return

        if path == "/api/students":
            self._handle_get_students(params)
        elif path == "/api/standards":
            self._handle_get_standards(params)
        elif path == "/api/submissions":
            self._handle_get_submissions(params)
        elif re.match(r"^/api/submissions/(\d+)/reviews$", path):
            match = re.match(r"^/api/submissions/(\d+)/reviews$", path)
            self._handle_get_reviews(int(match.group(1)))
        else:
            send_error(self, "Not found", 404)

    def do_POST(self):
        """Handle POST requests."""
        parsed = urlparse(self.path)
        path = parsed.path

        # Authenticate protected endpoints
        if not self._is_public_path(path):
            advisor_id = self._authenticate()
            if advisor_id is None:
                return

        if path == "/api/advisor/register":
            self._handle_advisor_register()
        elif path == "/api/advisor/login":
            self._handle_advisor_login()
        elif path == "/api/students":
            self._handle_create_student()
        elif path == "/api/standards/upload":
            self._handle_upload_standard()
        elif path == "/api/submissions/upload":
            self._handle_upload_submission()
        elif re.match(r"^/api/submissions/(\d+)/analyze$", path):
            match = re.match(r"^/api/submissions/(\d+)/analyze$", path)
            self._handle_analyze_submission(int(match.group(1)))
        elif re.match(r"^/api/submissions/(\d+)/approve$", path):
            match = re.match(r"^/api/submissions/(\d+)/approve$", path)
            self._handle_approve_submission(int(match.group(1)))
        else:
            send_error(self, "Not found", 404)

    # --- Advisor endpoints ---

    def _handle_advisor_register(self):
        data = parse_json_body(self)
        name = data.get("name", "").strip()
        email = data.get("email", "").strip()
        password = data.get("password", "")

        if not name or not email or not password:
            send_error(self, "Name, email, and password are required")
            return

        existing = db.get_advisor_by_email(email)
        if existing:
            send_error(self, "Email already registered", 409)
            return

        pw_hash = hash_password(password)
        advisor_id = db.create_advisor(name, email, pw_hash)
        send_json(self, {"id": advisor_id, "name": name, "email": email}, 201)

    def _handle_advisor_login(self):
        data = parse_json_body(self)
        email = data.get("email", "").strip()
        password = data.get("password", "")

        if not email or not password:
            send_error(self, "Email and password are required")
            return

        advisor = db.get_advisor_by_email(email)
        if not advisor or not verify_password(password, advisor["password_hash"]):
            send_error(self, "Invalid credentials", 401)
            return

        token = generate_id()
        db.create_session(token, advisor["id"])
        send_json(self, {
            "token": token,
            "advisor": {
                "id": advisor["id"],
                "name": advisor["name"],
                "email": advisor["email"],
            },
        })

    # --- Student endpoints ---

    def _handle_get_students(self, params):
        advisor_id = params.get("advisor_id", [None])[0]
        if not advisor_id:
            send_error(self, "advisor_id parameter required")
            return
        students = db.get_students_by_advisor(int(advisor_id))
        send_json(self, {"students": students})

    def _handle_create_student(self):
        data = parse_json_body(self)
        name = data.get("name", "").strip()
        email = data.get("email", "").strip()
        advisor_id = data.get("advisor_id")

        if not name or not email or not advisor_id:
            send_error(self, "Name, email, and advisor_id are required")
            return

        student_id = db.create_student(name, email, int(advisor_id))
        send_json(self, {"id": student_id, "name": name, "email": email}, 201)

    # --- Standards endpoints ---

    def _handle_get_standards(self, params):
        advisor_id = params.get("advisor_id", [None])[0]
        if not advisor_id:
            send_error(self, "advisor_id parameter required")
            return
        standards = db.get_standards_by_advisor(int(advisor_id))
        send_json(self, {"standards": standards})

    def _handle_upload_standard(self):
        form = parse_multipart_form(self)
        fields = form["fields"]
        files = form["files"]

        advisor_id = fields.get("advisor_id")
        title = fields.get("title", "")

        if not advisor_id or not title or not files:
            send_error(self, "advisor_id, title, and file are required")
            return

        file_info = files[0]
        filename = os.path.basename(file_info["filename"])
        file_data = file_info["data"]

        # Save file
        upload_dir = config.UPLOAD_DIR
        os.makedirs(upload_dir, exist_ok=True)
        filepath = os.path.join(upload_dir, f"{generate_id()}_{filename}")
        with open(filepath, "wb") as f:
            f.write(file_data)

        # Extract text content
        parser = PDFParser()
        result = parser.extract_text_from_bytes(file_data)
        content = "\n".join(p["text"] for p in result["pages"])

        standard_id = db.create_standard(
            int(advisor_id), title, filename, content
        )
        send_json(self, {"id": standard_id, "title": title, "filename": filename}, 201)

    # --- Submission endpoints ---

    def _handle_get_submissions(self, params):
        advisor_id = params.get("advisor_id", [None])[0]
        student_id = params.get("student_id", [None])[0]

        if advisor_id:
            submissions = db.get_submissions_by_advisor(int(advisor_id))
        elif student_id:
            submissions = db.get_submissions_by_student(int(student_id))
        else:
            send_error(self, "advisor_id or student_id parameter required")
            return

        send_json(self, {"submissions": submissions})

    def _handle_upload_submission(self):
        form = parse_multipart_form(self)
        fields = form["fields"]
        files = form["files"]

        student_id = fields.get("student_id")
        standard_id = fields.get("standard_id")

        if not student_id or not standard_id or not files:
            send_error(self, "student_id, standard_id, and file are required")
            return

        file_info = files[0]
        filename = os.path.basename(file_info["filename"])
        file_data = file_info["data"]

        # Determine version atomically using SQL MAX(version)+1
        version = db.get_next_version(int(student_id), int(standard_id))

        # Save file
        upload_dir = config.UPLOAD_DIR
        os.makedirs(upload_dir, exist_ok=True)
        filepath = os.path.join(upload_dir, f"{generate_id()}_{filename}")
        with open(filepath, "wb") as f:
            f.write(file_data)

        submission_id = db.create_submission(
            int(student_id), int(standard_id), filename, filepath, version
        )
        send_json(self, {
            "id": submission_id,
            "filename": filename,
            "version": version,
            "status": "pending",
        }, 201)

    def _handle_get_reviews(self, submission_id):
        reviews = db.get_reviews_by_submission(submission_id)
        # Parse issues JSON for each review
        for review in reviews:
            if review.get("issues"):
                try:
                    review["issues"] = json.loads(review["issues"])
                except (json.JSONDecodeError, TypeError):
                    pass
        send_json(self, {"reviews": reviews})

    def _handle_analyze_submission(self, submission_id):
        submission = db.get_submission_by_id(submission_id)
        if not submission:
            send_error(self, "Submission not found", 404)
            return

        # Get the standard
        standard = db.get_standard_by_id(submission["standard_id"])
        if not standard:
            send_error(self, "Standard not found", 404)
            return

        # Extract thesis text
        parser = PDFParser()
        thesis_result = parser.extract_text(submission["filepath"])
        thesis_pages = thesis_result["pages"]

        # Run analysis
        if config.LLM_API_KEY:
            analyzer = ThesisAnalyzer()
        else:
            analyzer = MockAnalyzer()

        analysis = analyzer.analyze(
            standard.get("content", ""),
            thesis_pages
        )

        # Save review
        issues_json = json.dumps(analysis["issues"], ensure_ascii=False)
        issue_count = len(analysis["issues"])
        status = "passed" if analysis["passed"] else "needs_revision"

        review_id = db.create_review(submission_id, issues_json, issue_count, status)
        db.update_submission_status(submission_id, status)

        # Send email if issues found, track delivery status
        email_sent = None
        if not analysis["passed"]:
            student = db.get_student_by_id(submission["student_id"])
            if student:
                email_service = EmailService()
                email_sent = email_service.send_revision_notice(
                    student["email"],
                    student["name"],
                    analysis["issues"],
                    submission.get("version", 1),
                )

        response_data = {
            "review_id": review_id,
            "status": status,
            "issue_count": issue_count,
            "issues": analysis["issues"],
            "summary": analysis["summary"],
            "passed": analysis["passed"],
        }
        if email_sent is not None:
            response_data["email_sent"] = email_sent

        send_json(self, response_data)

    def _handle_approve_submission(self, submission_id):
        submission = db.get_submission_by_id(submission_id)
        if not submission:
            send_error(self, "Submission not found", 404)
            return

        db.update_submission_status(submission_id, "approved")

        # Get student and advisor info
        email_sent = None
        student = db.get_student_by_id(submission["student_id"])
        if student:
            advisor = db.get_advisor_by_id(student["advisor_id"])
            if advisor:
                email_service = EmailService()
                email_sent = email_service.send_final_to_advisor(
                    advisor["email"],
                    advisor["name"],
                    student["name"],
                    submission["filepath"],
                )

        response_data = {
            "status": "approved",
            "message": "Submission approved and sent to advisor",
        }
        if email_sent is not None:
            response_data["email_sent"] = email_sent

        send_json(self, response_data)

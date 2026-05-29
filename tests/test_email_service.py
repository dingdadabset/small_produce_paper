"""Tests for the email service module."""

import os
import sys
from unittest.mock import patch, MagicMock
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

from app.email_service import EmailService


class TestEmailService:
    def test_create_service(self):
        service = EmailService(
            smtp_host="smtp.test.com",
            smtp_port=587,
            smtp_user="user@test.com",
            smtp_password="password",
            smtp_from="noreply@test.com",
        )
        assert service.smtp_host == "smtp.test.com"
        assert service.smtp_port == 587

    def test_revision_notice_message_structure(self):
        service = EmailService(
            smtp_host="smtp.test.com",
            smtp_port=587,
            smtp_user="user@test.com",
            smtp_password="pass",
            smtp_from="noreply@test.com",
        )

        issues = [
            {
                "page": 1,
                "category": "format",
                "description": "Wrong margins",
                "suggestion": "Use 2.5cm",
            },
            {
                "page": 5,
                "category": "citation",
                "description": "Missing references",
                "suggestion": "Add GB/T 7714 format refs",
            },
        ]

        msg = service._create_message(
            "student@uni.edu",
            "Thesis Review - Revision Required (Version 1)",
            "<html><body>Test</body></html>",
        )

        assert msg["To"] == "student@uni.edu"
        assert msg["From"] == "noreply@test.com"
        assert "Revision Required" in msg["Subject"]
        assert isinstance(msg, MIMEMultipart)

    def test_final_advisor_message_structure(self):
        service = EmailService(
            smtp_host="smtp.test.com",
            smtp_port=587,
            smtp_user="user@test.com",
            smtp_password="pass",
            smtp_from="noreply@test.com",
        )

        msg = service._create_message(
            "advisor@uni.edu",
            "Thesis Ready for Innovation Review - Alice",
            "<html><body>Ready for review</body></html>",
        )

        assert msg["To"] == "advisor@uni.edu"
        assert "Innovation Review" in msg["Subject"]

    @patch("app.email_service.smtplib.SMTP")
    def test_send_revision_notice(self, mock_smtp_class):
        mock_server = MagicMock()
        mock_smtp_class.return_value.__enter__ = MagicMock(return_value=mock_server)
        mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

        service = EmailService(
            smtp_host="smtp.test.com",
            smtp_port=587,
            smtp_user="user@test.com",
            smtp_password="pass",
            smtp_from="noreply@test.com",
        )

        issues = [
            {
                "page": 1,
                "category": "format",
                "description": "Wrong margins",
                "suggestion": "Use 2.5cm",
            },
        ]

        result = service.send_revision_notice(
            "student@uni.edu", "Alice", issues, 1
        )
        assert result is True
        mock_server.send_message.assert_called_once()

    @patch("app.email_service.smtplib.SMTP")
    def test_send_final_to_advisor(self, mock_smtp_class, tmp_path):
        mock_server = MagicMock()
        mock_smtp_class.return_value.__enter__ = MagicMock(return_value=mock_server)
        mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

        # Create a fake PDF file
        pdf_path = tmp_path / "thesis.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 fake content")

        service = EmailService(
            smtp_host="smtp.test.com",
            smtp_port=587,
            smtp_user="user@test.com",
            smtp_password="pass",
            smtp_from="noreply@test.com",
        )

        result = service.send_final_to_advisor(
            "advisor@uni.edu", "Dr. Smith", "Alice", str(pdf_path)
        )
        assert result is True
        mock_server.send_message.assert_called_once()

    @patch("app.email_service.smtplib.SMTP")
    def test_send_test_success(self, mock_smtp_class):
        mock_server = MagicMock()
        mock_smtp_class.return_value.__enter__ = MagicMock(return_value=mock_server)
        mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

        service = EmailService(
            smtp_host="smtp.test.com",
            smtp_port=587,
            smtp_user="user@test.com",
            smtp_password="pass",
            smtp_from="noreply@test.com",
        )

        result = service.send_test()
        assert result is True

    @patch("app.email_service.smtplib.SMTP")
    def test_send_test_failure(self, mock_smtp_class):
        mock_smtp_class.side_effect = Exception("Connection refused")

        service = EmailService(
            smtp_host="invalid.host",
            smtp_port=587,
            smtp_user="user@test.com",
            smtp_password="pass",
            smtp_from="noreply@test.com",
        )

        result = service.send_test()
        assert result is False

"""Email notification service using smtplib and email.mime."""

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

from .config import config


class EmailService:
    """Sends email notifications for thesis review events."""

    def __init__(self, smtp_host=None, smtp_port=None, smtp_user=None,
                 smtp_password=None, smtp_from=None):
        self.smtp_host = smtp_host or config.SMTP_HOST
        self.smtp_port = smtp_port or config.SMTP_PORT
        self.smtp_user = smtp_user or config.SMTP_USER
        self.smtp_password = smtp_password or config.SMTP_PASSWORD
        self.smtp_from = smtp_from or config.SMTP_FROM

    def send_revision_notice(self, student_email, student_name, issues, version):
        """Send revision notice to student with identified issues.

        Args:
            student_email: Student's email address.
            student_name: Student's name.
            issues: List of issue dicts with page, category, description, suggestion.
            version: Current submission version number.
        """
        subject = f"Thesis Review - Revision Required (Version {version})"

        issues_html = ""
        for i, issue in enumerate(issues, 1):
            issues_html += f"""
            <tr>
                <td>{i}</td>
                <td>Page {issue.get('page', 'N/A')}</td>
                <td><strong>{issue.get('category', 'general').upper()}</strong></td>
                <td>{issue.get('description', '')}</td>
                <td>{issue.get('suggestion', '')}</td>
            </tr>"""

        html_body = f"""
        <html>
        <body>
            <h2>Thesis Review Report</h2>
            <p>Dear {student_name},</p>
            <p>Your thesis submission (version {version}) has been reviewed.
               The following issues need to be addressed:</p>
            <table border="1" cellpadding="5" cellspacing="0">
                <tr>
                    <th>#</th>
                    <th>Location</th>
                    <th>Category</th>
                    <th>Description</th>
                    <th>Suggestion</th>
                </tr>
                {issues_html}
            </table>
            <p>Please revise your thesis and resubmit.</p>
            <p>Best regards,<br>Thesis Review System</p>
        </body>
        </html>
        """

        msg = self._create_message(student_email, subject, html_body)
        return self._send(msg)

    def send_final_to_advisor(self, advisor_email, advisor_name,
                              student_name, thesis_filepath):
        """Send final thesis to advisor for innovation review.

        Args:
            advisor_email: Advisor's email address.
            advisor_name: Advisor's name.
            student_name: Student's name.
            thesis_filepath: Path to the thesis PDF file.
        """
        subject = f"Thesis Ready for Innovation Review - {student_name}"

        html_body = f"""
        <html>
        <body>
            <h2>Thesis Ready for Review</h2>
            <p>Dear Prof. {advisor_name},</p>
            <p>{student_name}'s thesis has passed the automated format and content review.
               The thesis is now ready for your innovation and contribution assessment.</p>
            <p>The thesis PDF is attached to this email.</p>
            <p>Best regards,<br>Thesis Review System</p>
        </body>
        </html>
        """

        msg = self._create_message(advisor_email, subject, html_body)

        # Attach the PDF
        try:
            with open(thesis_filepath, "rb") as f:
                pdf_data = f.read()
            attachment = MIMEApplication(pdf_data, _subtype="pdf")
            attachment.add_header(
                "Content-Disposition", "attachment",
                filename=f"{student_name}_thesis.pdf"
            )
            msg.attach(attachment)
        except (IOError, OSError):
            pass  # Continue without attachment if file not found

        return self._send(msg)

    def send_test(self):
        """Test SMTP connectivity.

        Returns:
            True if connection successful, False otherwise.
        """
        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=10) as server:
                server.ehlo()
                if self.smtp_port == 587:
                    server.starttls()
                if self.smtp_user and self.smtp_password:
                    server.login(self.smtp_user, self.smtp_password)
            return True
        except Exception:
            return False

    def _create_message(self, to_email, subject, html_body):
        """Create a MIME multipart email message."""
        msg = MIMEMultipart("mixed")
        msg["From"] = self.smtp_from
        msg["To"] = to_email
        msg["Subject"] = subject

        html_part = MIMEText(html_body, "html", "utf-8")
        msg.attach(html_part)
        return msg

    def _send(self, msg):
        """Send an email message via SMTP.

        Returns:
            True if sent successfully, False otherwise.
        """
        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=30) as server:
                server.ehlo()
                if self.smtp_port == 587:
                    server.starttls()
                if self.smtp_user and self.smtp_password:
                    server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            return True
        except Exception:
            return False

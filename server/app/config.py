"""Configuration management for the Thesis Review System."""

import os


class Config:
    """Configuration loaded from environment variables with sensible defaults."""

    def __init__(self):
        self.DATABASE_PATH = os.environ.get(
            "DATABASE_PATH", os.path.join("server", "data", "thesis.db")
        )
        self.UPLOAD_DIR = os.environ.get(
            "UPLOAD_DIR", os.path.join("server", "uploads")
        )
        self.SMTP_HOST = os.environ.get("SMTP_HOST", "")
        self.SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
        self.SMTP_USER = os.environ.get("SMTP_USER", "")
        self.SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
        self.SMTP_FROM = os.environ.get("SMTP_FROM", "")
        self.LLM_API_URL = os.environ.get(
            "LLM_API_URL", "https://api.openai.com/v1/chat/completions"
        )
        self.LLM_API_KEY = os.environ.get("LLM_API_KEY", "")
        self.LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4")
        self.SERVER_HOST = os.environ.get("SERVER_HOST", "0.0.0.0")
        self.SERVER_PORT = int(os.environ.get("SERVER_PORT", "8080"))
        self.PASS_THRESHOLD = int(os.environ.get("PASS_THRESHOLD", "3"))


config = Config()

"""Pytest fixtures for the Thesis Review System tests."""

import os
import sys
import pytest

# Add server directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

from app.database import init_db, get_connection, close_connection, _local
from app.analyzer import MockAnalyzer


@pytest.fixture
def tmp_database():
    """Create an in-memory SQLite database for testing."""
    # Clear any existing thread-local connection
    if hasattr(_local, "connection") and _local.connection is not None:
        _local.connection.close()
        _local.connection = None

    conn = init_db(":memory:")
    yield conn
    conn.close()
    _local.connection = None


@pytest.fixture
def sample_pdf_bytes():
    """Create minimal valid PDF bytes for testing."""
    # This is a minimal but syntactically valid PDF
    pdf = b"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj

2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj

3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]
   /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>
endobj

4 0 obj
<< /Length 44 >>
stream
BT
/F1 12 Tf
100 700 Td
(Hello World) Tj
ET
endstream
endobj

5 0 obj
<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>
endobj

xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000266 00000 n 
0000000360 00000 n 

trailer
<< /Size 6 /Root 1 0 R >>
startxref
441
%%EOF"""
    return pdf


@pytest.fixture
def mock_analyzer():
    """Create a MockAnalyzer instance."""
    return MockAnalyzer()

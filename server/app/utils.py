"""Utility functions for the Thesis Review System."""

import hashlib
import json
import os
import uuid


def parse_multipart_form(handler):
    """Parse multipart/form-data from an HTTP request handler.

    Args:
        handler: BaseHTTPRequestHandler instance.

    Returns:
        dict with keys:
            - fields: dict of field name -> value
            - files: list of {filename, data, content_type}
    """
    content_type = handler.headers.get("Content-Type", "")
    if "multipart/form-data" not in content_type:
        return {"fields": {}, "files": []}

    # Extract boundary
    boundary = None
    for part in content_type.split(";"):
        part = part.strip()
        if part.startswith("boundary="):
            boundary = part[9:].strip('"')
            break

    if not boundary:
        return {"fields": {}, "files": []}

    content_length = int(handler.headers.get("Content-Length", 0))
    body = handler.rfile.read(content_length)

    return parse_multipart_body(body, boundary)


def parse_multipart_body(body, boundary):
    """Parse multipart body given the boundary.

    Args:
        body: Raw body bytes.
        boundary: Multipart boundary string.

    Returns:
        dict with fields and files.
    """
    fields = {}
    files = []

    boundary_bytes = boundary.encode("utf-8") if isinstance(boundary, str) else boundary
    delimiter = b"--" + boundary_bytes

    parts = body.split(delimiter)
    for part in parts[1:]:  # Skip preamble
        if part.startswith(b"--"):
            break  # End marker

        # Split headers from body
        if b"\r\n\r\n" in part:
            headers_raw, content = part.split(b"\r\n\r\n", 1)
        elif b"\n\n" in part:
            headers_raw, content = part.split(b"\n\n", 1)
        else:
            continue

        # Remove trailing CRLF
        if content.endswith(b"\r\n"):
            content = content[:-2]
        elif content.endswith(b"\n"):
            content = content[:-1]

        # Parse part headers
        headers_str = headers_raw.decode("utf-8", errors="replace")
        disposition = ""
        content_type_part = "text/plain"
        for line in headers_str.split("\r\n"):
            if not line.strip():
                continue
            lower = line.lower()
            if lower.startswith("content-disposition:"):
                disposition = line.split(":", 1)[1].strip()
            elif lower.startswith("content-type:"):
                content_type_part = line.split(":", 1)[1].strip()

        # Extract name and filename from Content-Disposition
        name = None
        filename = None
        for item in disposition.split(";"):
            item = item.strip()
            if item.startswith("name="):
                name = item[5:].strip('"')
            elif item.startswith("filename="):
                filename = item[9:].strip('"')

        if filename:
            files.append({
                "filename": filename,
                "data": content,
                "content_type": content_type_part,
            })
        elif name:
            fields[name] = content.decode("utf-8", errors="replace")

    return {"fields": fields, "files": files}


def parse_json_body(handler):
    """Parse JSON body from an HTTP request handler.

    Args:
        handler: BaseHTTPRequestHandler instance.

    Returns:
        Parsed JSON as dict, or empty dict on failure.
    """
    try:
        content_length = int(handler.headers.get("Content-Length", 0))
        if content_length == 0:
            return {}
        body = handler.rfile.read(content_length)
        return json.loads(body.decode("utf-8"))
    except (json.JSONDecodeError, ValueError, TypeError):
        return {}


def send_json(handler, data, status=200):
    """Send a JSON response.

    Args:
        handler: BaseHTTPRequestHandler instance.
        data: Data to serialize as JSON.
        status: HTTP status code.
    """
    response = json.dumps(data, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(response)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
    handler.end_headers()
    handler.wfile.write(response)


def send_error(handler, message, status=400):
    """Send a JSON error response.

    Args:
        handler: BaseHTTPRequestHandler instance.
        message: Error message string.
        status: HTTP status code.
    """
    send_json(handler, {"error": message}, status=status)


def hash_password(password):
    """Hash a password with salt using PBKDF2-HMAC-SHA256.

    Uses 100,000 iterations to resist brute-force attacks.

    Args:
        password: Plain text password.

    Returns:
        String in format 'salt:hash' (both hex-encoded).
    """
    salt = os.urandom(16)
    pw_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 100_000
    )
    return f"{salt.hex()}:{pw_hash.hex()}"


def verify_password(password, stored_hash):
    """Verify a password against a stored hash.

    Args:
        password: Plain text password to verify.
        stored_hash: Previously stored hash in 'salt:hash' format.

    Returns:
        True if password matches, False otherwise.
    """
    try:
        salt_hex, pw_hash_hex = stored_hash.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(pw_hash_hex)
        computed = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, 100_000
        )
        return computed == expected
    except (ValueError, AttributeError):
        return False


def generate_id():
    """Generate a unique ID string.

    Returns:
        UUID4 string.
    """
    return str(uuid.uuid4())

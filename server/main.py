"""Entry point for the Thesis Review System backend server."""

import os
import sys
import argparse
from http.server import ThreadingHTTPServer

# Add server directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.api import APIHandler
from app.config import config
from app.database import init_db


def main():
    """Start the Thesis Review System server."""
    parser = argparse.ArgumentParser(description="Thesis Review System Server")
    parser.add_argument(
        "--port", type=int, default=config.SERVER_PORT,
        help=f"Port to listen on (default: {config.SERVER_PORT})"
    )
    parser.add_argument(
        "--host", type=str, default=config.SERVER_HOST,
        help=f"Host to bind to (default: {config.SERVER_HOST})"
    )
    args = parser.parse_args()

    # Create required directories
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(config.DATABASE_PATH), exist_ok=True)

    # Initialize database
    init_db(config.DATABASE_PATH)

    # Start server
    server_address = (args.host, args.port)
    httpd = ThreadingHTTPServer(server_address, APIHandler)

    print("=" * 50)
    print("  Thesis Review System - Backend Server")
    print("=" * 50)
    print(f"  URL: http://{args.host}:{args.port}")
    print(f"  Database: {config.DATABASE_PATH}")
    print(f"  Uploads: {config.UPLOAD_DIR}")
    print(f"  LLM: {'Configured' if config.LLM_API_KEY else 'Mock mode'}")
    print("=" * 50)
    print("  Press Ctrl+C to stop")
    print()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        httpd.shutdown()


if __name__ == "__main__":
    main()

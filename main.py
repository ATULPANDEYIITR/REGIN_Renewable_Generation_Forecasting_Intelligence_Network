"""Local entry point for the REGIN application."""

from __future__ import annotations

import uvicorn

from regin.config import APP_HOST, APP_PORT


def main() -> None:
    """Run the REGIN ASGI application using environment-backed host settings."""
    uvicorn.run("regin.api:app", host=APP_HOST, port=APP_PORT, reload=False)


if __name__ == "__main__":
    main()

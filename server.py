"""Entry point for hosts that import the app from the project root, such as Vercel (see vercel.json).

Locally, run the same app with: python -m uvicorn app.main:app --app-dir backend
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from app.main import app  # noqa: E402

__all__ = ["app"]

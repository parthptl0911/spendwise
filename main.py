"""
main.py — SpendWise root entry point.

This file exists so uvicorn can be launched as:
    uvicorn main:app --reload

The actual application is defined in app/main.py.
"""
from app.main import app  # noqa: F401 — re-exported for uvicorn

__all__ = ["app"]

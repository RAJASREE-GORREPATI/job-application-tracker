"""Tests for the Vercel rewrite path restoration in app.py."""

import os
import sys
import tempfile

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app  # noqa: E402


def test_rewritten_stats_path_routes_to_stats():
    """A Vercel-rewritten /stats request must not land on the home page."""
    client = app.test_client()
    html = client.get("/api/index?__path=stats").get_data(as_text=True)
    assert "Your job hunt at a glance" in html or "nothing to chart" in html


def test_rewritten_search_keeps_query_params():
    client = app.test_client()
    response = client.get("/api/index?__path=&q=google")
    assert response.status_code == 200
    assert "google" in response.get_data(as_text=True)

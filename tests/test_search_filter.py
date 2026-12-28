"""Tests for Day 3: search by company/role and filter by status."""

import os
import sys
import tempfile
from datetime import date

# Point the app at a throwaway database before importing it, so tests
# never touch the real applications.db.
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from app import Application, app, db  # noqa: E402

SAMPLES = [
    ("Google", "Software Engineer", "Interview"),
    ("Amazon", "Python Developer", "Screening"),
    ("Microsoft", "Backend Developer", "Applied"),
    ("Netflix", "Full Stack Developer", "Applied"),
]


@pytest.fixture()
def client():
    """A test client backed by a freshly seeded database."""
    with app.app_context():
        db.drop_all()
        db.create_all()
        for company, role, status in SAMPLES:
            db.session.add(
                Application(
                    company=company,
                    role=role,
                    status=status,
                    date_applied=date.today(),
                )
            )
        db.session.commit()
    app.config["TESTING"] = True
    return app.test_client()


def test_search_matches_company_case_insensitively(client):
    html = client.get("/?q=google").get_data(as_text=True)
    assert "Google" in html
    assert "Amazon" not in html


def test_search_matches_role(client):
    html = client.get("/?q=python").get_data(as_text=True)
    assert "Amazon" in html
    assert "Google" not in html


def test_filter_by_status(client):
    html = client.get("/?status=Applied").get_data(as_text=True)
    assert "Microsoft" in html
    assert "Netflix" in html
    assert "Google" not in html


def test_search_and_status_combine(client):
    html = client.get("/?q=developer&status=Applied").get_data(as_text=True)
    assert "Microsoft" in html
    assert "Netflix" in html
    assert "Amazon" not in html  # Developer, but Screening


def test_no_matches_shows_empty_state(client):
    html = client.get("/?q=doesnotexist").get_data(as_text=True)
    assert "No applications match your search" in html


def test_unknown_status_is_ignored(client):
    html = client.get("/?status=Banana").get_data(as_text=True)
    for company, _role, _status in SAMPLES:
        assert company in html


def test_unfiltered_list_shows_everything(client):
    html = client.get("/").get_data(as_text=True)
    for company, _role, _status in SAMPLES:
        assert company in html

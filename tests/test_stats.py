"""Tests for Day 4: the stats dashboard."""

import os
import sys
import tempfile
from datetime import date, timedelta

# Point the app at a throwaway database before importing it, so tests
# never touch the real applications.db.
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from app import Application, app, db  # noqa: E402


@pytest.fixture()
def client():
    """A test client backed by an empty database."""
    with app.app_context():
        db.drop_all()
        db.create_all()
    app.config["TESTING"] = True
    return app.test_client()


def _add(company, status, days_ago=0):
    with app.app_context():
        db.session.add(
            Application(
                company=company,
                role="Software Engineer",
                status=status,
                date_applied=date.today() - timedelta(days=days_ago),
            )
        )
        db.session.commit()


def test_stats_page_loads_with_no_applications(client):
    response = client.get("/stats")
    assert response.status_code == 200
    assert "nothing to chart" in response.get_data(as_text=True)


def test_stats_counts_total_active_and_interviews(client):
    _add("Google", "Interview")
    _add("Amazon", "Applied")
    _add("Airbnb", "Rejected")
    html = client.get("/stats").get_data(as_text=True)
    assert '<span class="number">3</span>' in html  # total
    assert '<span class="number">2</span>' in html  # still active
    assert '<span class="number">1</span>' in html  # interview/offer


def test_stats_shows_every_status_even_when_zero(client):
    _add("Google", "Applied")
    html = client.get("/stats").get_data(as_text=True)
    for status in ("Applied", "Screening", "Interview", "Offer",
                   "Rejected", "Withdrawn"):
        assert status in html
    assert "1 (100%)" in html


def test_stats_weekly_chart_covers_last_eight_weeks(client):
    _add("Google", "Applied", days_ago=0)
    _add("Amazon", "Applied", days_ago=30)
    html = client.get("/stats").get_data(as_text=True)
    assert "Applications per week" in html
    assert html.count('class="bar-row"') >= 8

"""Tests for Day 5: follow-up reminders for stale applications."""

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


def _add(company, status="Applied", applied_days_ago=0, followed_up_days_ago=None):
    with app.app_context():
        application = Application(
            company=company,
            role="Software Engineer",
            status=status,
            date_applied=date.today() - timedelta(days=applied_days_ago),
            last_follow_up_date=(
                date.today() - timedelta(days=followed_up_days_ago)
                if followed_up_days_ago is not None
                else None
            ),
        )
        db.session.add(application)
        db.session.commit()
        return application.id


def test_stale_application_appears_in_reminders(client):
    _add("Google", applied_days_ago=10)
    html = client.get("/reminders").get_data(as_text=True)
    assert "Google" in html
    assert "10 days" in html


def test_recent_application_is_not_a_reminder(client):
    _add("Google", applied_days_ago=3)
    html = client.get("/reminders").get_data(as_text=True)
    assert "Nothing needs a follow-up" in html


def test_closed_statuses_never_need_follow_up(client):
    for status in ("Offer", "Rejected", "Withdrawn"):
        _add(status + " Co", status=status, applied_days_ago=30)
    html = client.get("/reminders").get_data(as_text=True)
    assert "Nothing needs a follow-up" in html


def test_recent_follow_up_clears_staleness(client):
    _add("Google", applied_days_ago=30, followed_up_days_ago=1)
    html = client.get("/reminders").get_data(as_text=True)
    assert "Nothing needs a follow-up" in html


def test_marking_followed_up_removes_reminder(client):
    application_id = _add("Google", applied_days_ago=10)
    response = client.post(f"/applications/{application_id}/follow-up")
    assert response.status_code == 302
    html = client.get("/reminders").get_data(as_text=True)
    assert "Nothing needs a follow-up" in html
    with app.app_context():
        application = db.get_or_404(Application, application_id)
        assert application.last_follow_up_date == date.today()


def test_reminders_sorted_longest_waiting_first(client):
    _add("Newer Co", applied_days_ago=8)
    _add("Older Co", applied_days_ago=20)
    html = client.get("/reminders").get_data(as_text=True)
    assert html.index("Older Co") < html.index("Newer Co")


def test_home_page_banner_counts_reminders(client):
    _add("Google", applied_days_ago=10)
    _add("Amazon", applied_days_ago=1)
    html = client.get("/").get_data(as_text=True)
    assert "1 application" in html
    assert "needs a follow-up" in html

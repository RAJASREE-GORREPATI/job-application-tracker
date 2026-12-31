"""Tests for Day 6: CSV export of applications."""

import csv
import io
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


def _add(company, role="Software Engineer", status="Applied", **kwargs):
    with app.app_context():
        application = Application(
            company=company, role=role, status=status, **kwargs
        )
        db.session.add(application)
        db.session.commit()
        return application.id


def _rows(response):
    return list(csv.reader(io.StringIO(response.get_data(as_text=True))))


def test_export_downloads_csv_with_header_and_rows(client):
    _add(
        "Google",
        status="Interview",
        date_applied=date(2026, 12, 20),
        job_url="https://example.com/jobs/1",
        notes="Referred by a friend",
        last_follow_up_date=date(2026, 12, 27),
    )
    response = client.get("/export.csv")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    disposition = response.headers["Content-Disposition"]
    assert disposition.startswith("attachment;")
    assert f"job-applications-{date.today().isoformat()}.csv" in disposition
    assert _rows(response) == [
        [
            "Company",
            "Role",
            "Status",
            "Date Applied",
            "Job URL",
            "Notes",
            "Last Follow-up",
        ],
        [
            "Google",
            "Software Engineer",
            "Interview",
            "2026-12-20",
            "https://example.com/jobs/1",
            "Referred by a friend",
            "2026-12-27",
        ],
    ]


def test_export_empty_database_is_header_only(client):
    rows = _rows(client.get("/export.csv"))
    assert len(rows) == 1
    assert rows[0][0] == "Company"


def test_export_respects_search_and_status_filters(client):
    _add("Google", status="Interview", date_applied=date.today())
    _add("Amazon", role="Python Developer", date_applied=date.today())
    _add("Netflix", status="Interview", date_applied=date.today())

    by_search = _rows(client.get("/export.csv?q=python"))
    assert [row[0] for row in by_search[1:]] == ["Amazon"]

    by_status = _rows(client.get("/export.csv?status=Interview"))
    assert sorted(row[0] for row in by_status[1:]) == ["Google", "Netflix"]

    both = _rows(client.get("/export.csv?q=google&status=Applied"))
    assert both[1:] == []


def test_export_unknown_status_exports_everything(client):
    _add("Google", date_applied=date.today())
    rows = _rows(client.get("/export.csv?status=Nonsense"))
    assert [row[0] for row in rows[1:]] == ["Google"]


def test_export_quotes_commas_and_newlines(client):
    _add(
        "Acme, Inc.",
        notes="First line\nSecond line",
        date_applied=date.today() - timedelta(days=1),
    )
    rows = _rows(client.get("/export.csv"))
    assert rows[1][0] == "Acme, Inc."
    assert rows[1][5] == "First line\nSecond line"


def test_export_neutralises_spreadsheet_formulas(client):
    _add("=SUM(A1:A9)", notes="@evil", date_applied=date.today())
    rows = _rows(client.get("/export.csv"))
    assert rows[1][0] == "'=SUM(A1:A9)"
    assert rows[1][5] == "'@evil"


def test_home_page_links_to_export(client):
    html = client.get("/?status=Interview").get_data(as_text=True)
    assert "Export CSV" in html
    assert "/export.csv?status=Interview" in html

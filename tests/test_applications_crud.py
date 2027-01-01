"""Tests for the core application flow: list, add, edit, delete.

Feature-specific suites (search, stats, reminders, CSV export) live in
their own files; this one covers the basics every other page builds on,
including the form validation shared by add and edit.
"""

import os
import sys
import tempfile
from datetime import date, timedelta

# Point the app at a throwaway database before importing it, so tests
# never touch the real applications.db.
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_tmp_db.name}")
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


def _add(client, company="Google", role="Software Engineer", **overrides):
    """POST a valid add-application form, with optional field overrides."""
    form = {
        "company": company,
        "role": role,
        "status": "Applied",
        "date_applied": date.today().isoformat(),
        "job_url": "",
        "notes": "",
    }
    form.update(overrides)
    return client.post("/add", data=form)


def _only_application():
    with app.app_context():
        return Application.query.one()


def test_empty_home_page_invites_first_application(client):
    html = client.get("/").get_data(as_text=True)
    assert "No applications yet" in html


def test_add_application_redirects_and_lists_it(client):
    response = _add(client, notes="Referred by a friend")
    assert response.status_code == 302

    html = client.get("/").get_data(as_text=True)
    assert "Google" in html
    assert "Software Engineer" in html
    assert _only_application().notes == "Referred by a friend"


def test_applications_list_most_recent_first(client):
    _add(
        client,
        company="Older Co",
        date_applied=(date.today() - timedelta(days=5)).isoformat(),
    )
    _add(client, company="Newer Co")

    html = client.get("/").get_data(as_text=True)
    assert html.index("Newer Co") < html.index("Older Co")


def test_add_trims_whitespace_and_blanks_become_none(client):
    _add(client, company="  Google  ", job_url="   ", notes="  ")
    application = _only_application()
    assert application.company == "Google"
    assert application.job_url is None
    assert application.notes is None


@pytest.mark.parametrize(
    "overrides",
    [
        {"company": ""},
        {"company": "   "},
        {"role": ""},
        {"status": "Banana"},
        {"date_applied": "31-12-2026"},
    ],
)
def test_add_rejects_invalid_input(client, overrides):
    assert _add(client, **overrides).status_code == 400
    with app.app_context():
        assert Application.query.count() == 0


def test_edit_form_is_prefilled_and_saves_changes(client):
    _add(client)
    application_id = _only_application().id

    html = client.get(f"/applications/{application_id}/edit").get_data(
        as_text=True
    )
    assert 'value="Google"' in html

    response = client.post(
        f"/applications/{application_id}/edit",
        data={
            "company": "Google",
            "role": "Senior Software Engineer",
            "status": "Interview",
            "date_applied": date.today().isoformat(),
            "job_url": "https://example.com/job",
            "notes": "Phone screen booked",
        },
    )
    assert response.status_code == 302
    application = _only_application()
    assert application.role == "Senior Software Engineer"
    assert application.status == "Interview"
    assert application.job_url == "https://example.com/job"


def test_edit_rejects_invalid_input_without_saving(client):
    _add(client)
    application_id = _only_application().id

    response = client.post(
        f"/applications/{application_id}/edit",
        data={"company": "", "role": "Software Engineer", "status": "Applied"},
    )
    assert response.status_code == 400
    assert _only_application().company == "Google"


def test_delete_removes_the_application(client):
    _add(client)
    application_id = _only_application().id

    response = client.post(f"/applications/{application_id}/delete")
    assert response.status_code == 302
    with app.app_context():
        assert Application.query.count() == 0


def test_delete_is_post_only(client):
    """A plain link (GET) must never delete anything."""
    _add(client)
    application_id = _only_application().id

    assert client.get(f"/applications/{application_id}/delete").status_code == 405
    with app.app_context():
        assert Application.query.count() == 1


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/applications/9999/edit"),
        ("post", "/applications/9999/delete"),
        ("post", "/applications/9999/follow-up"),
    ],
)
def test_unknown_application_id_is_404(client, method, path):
    assert getattr(client, method)(path).status_code == 404

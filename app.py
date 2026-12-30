"""Job Application Tracker — a Flask app to track job applications.

Built one piece at a time. Day 1: project skeleton, database model,
list applications, and add a new application.
Day 2: edit and delete an application.
Day 3: search by company or role, and filter by status.
Day 4: stats dashboard (pipeline counts and applications per week).
Day 5: follow-up reminders for stale applications.
"""

import os
from datetime import date, timedelta

from flask import Flask, abort, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, or_, text

app = Flask(__name__)
# On Vercel the filesystem is read-only except /tmp, so keep the
# demo database there. Locally it lives in the instance folder.
_default_db = (
    "sqlite:////tmp/applications.db"
    if os.environ.get("VERCEL")
    else "sqlite:///applications.db"
)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", _default_db
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# The stages an application moves through.
STATUSES = ["Applied", "Screening", "Interview", "Offer", "Rejected", "Withdrawn"]

# An active application with no follow-up for this many days is stale.
FOLLOW_UP_AFTER_DAYS = 7
# Offer/Rejected/Withdrawn need no chasing; the rest do.
FOLLOW_UP_STATUSES = ("Applied", "Screening", "Interview")


class Application(db.Model):
    """One job application."""

    id = db.Column(db.Integer, primary_key=True)
    company = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Applied")
    date_applied = db.Column(db.Date, nullable=False, default=date.today)
    job_url = db.Column(db.String(500))
    notes = db.Column(db.Text)
    last_follow_up_date = db.Column(db.Date)

    @property
    def last_touch_date(self):
        """Most recent contact: last follow-up, else the application date."""
        return self.last_follow_up_date or self.date_applied

    def days_since_touch(self, today=None):
        """Whole days since the last touch (never negative)."""
        return max(0, ((today or date.today()) - self.last_touch_date).days)

    def needs_follow_up(self, today=None):
        """True when an active application has gone quiet too long."""
        return (
            self.status in FOLLOW_UP_STATUSES
            and self.days_since_touch(today) >= FOLLOW_UP_AFTER_DAYS
        )

    def __repr__(self):
        return f"<Application {self.company} - {self.role} ({self.status})>"


@app.route("/")
def index():
    """List applications, most recent first.

    Optional query parameters narrow the list:
    ``q`` searches company and role (case-insensitive), and
    ``status`` keeps only applications in that pipeline stage.
    An unknown status is ignored rather than erroring, so a stale
    bookmark still shows the full list.
    """
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    if status not in STATUSES:
        status = ""

    query = Application.query
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Application.company.ilike(pattern),
                Application.role.ilike(pattern),
            )
        )
    if status:
        query = query.filter(Application.status == status)

    applications = query.order_by(
        Application.date_applied.desc(), Application.id.desc()
    ).all()
    return render_template(
        "index.html",
        applications=applications,
        statuses=STATUSES,
        search=search,
        selected_status=status,
        is_filtered=bool(search or status),
        reminder_count=sum(
            1 for a in Application.query.all() if a.needs_follow_up()
        ),
    )


def _apply_form(application):
    """Copy submitted form fields onto an application, validating input."""
    company = request.form.get("company", "").strip()
    role = request.form.get("role", "").strip()
    status = request.form.get("status", "Applied")
    if not company or not role:
        abort(400, "Company and role are required.")
    if status not in STATUSES:
        abort(400, "Unknown status.")
    application.company = company
    application.role = role
    application.status = status
    application.job_url = request.form.get("job_url", "").strip() or None
    application.notes = request.form.get("notes", "").strip() or None
    date_applied = request.form.get("date_applied", "").strip()
    if date_applied:
        try:
            application.date_applied = date.fromisoformat(date_applied)
        except ValueError:
            abort(400, "Date applied must be in YYYY-MM-DD format.")
    return application


@app.route("/add", methods=["GET", "POST"])
def add_application():
    """Add a new application."""
    if request.method == "POST":
        application = _apply_form(Application())
        db.session.add(application)
        db.session.commit()
        return redirect(url_for("index"))
    return render_template("add.html", statuses=STATUSES)


@app.route("/applications/<int:application_id>/edit", methods=["GET", "POST"])
def edit_application(application_id):
    """Edit an existing application."""
    application = db.get_or_404(Application, application_id)
    if request.method == "POST":
        _apply_form(application)
        db.session.commit()
        return redirect(url_for("index"))
    return render_template(
        "edit.html", application=application, statuses=STATUSES
    )


@app.route("/applications/<int:application_id>/delete", methods=["POST"])
def delete_application(application_id):
    """Delete an application (POST only, so links can't trigger it)."""
    application = db.get_or_404(Application, application_id)
    db.session.delete(application)
    db.session.commit()
    return redirect(url_for("index"))


@app.route("/reminders")
def reminders():
    """List stale applications that need a follow-up, longest-waiting first."""
    today = date.today()
    stale = [
        a for a in Application.query.all() if a.needs_follow_up(today)
    ]
    stale.sort(key=lambda a: a.days_since_touch(today), reverse=True)
    return render_template(
        "reminders.html",
        reminders=stale,
        today=today,
        threshold=FOLLOW_UP_AFTER_DAYS,
    )


@app.route("/applications/<int:application_id>/follow-up", methods=["POST"])
def mark_followed_up(application_id):
    """Record that you followed up today, clearing its reminder."""
    application = db.get_or_404(Application, application_id)
    application.last_follow_up_date = date.today()
    db.session.commit()
    return redirect(url_for("reminders"))


@app.route("/stats")
def stats():
    """Show a dashboard of pipeline counts and weekly application volume.

    Counts every application per pipeline status (including statuses
    with none yet, so the funnel shape is visible), plus how many
    were sent in each of the last 8 calendar weeks (Monday-start).
    """
    applications = Application.query.all()
    total = len(applications)

    status_counts = []
    for status in STATUSES:
        count = sum(1 for a in applications if a.status == status)
        percent = round(100 * count / total) if total else 0
        status_counts.append(
            {"status": status, "count": count, "percent": percent}
        )

    active = sum(
        1 for a in applications if a.status not in ("Rejected", "Withdrawn")
    )
    in_interview_or_offer = sum(
        1 for a in applications if a.status in ("Interview", "Offer")
    )

    # Bucket applications into the last 8 Monday-start weeks.
    today = date.today()
    this_monday = today - timedelta(days=today.weekday())
    weekly = []
    for weeks_ago in range(7, -1, -1):
        week_start = this_monday - timedelta(weeks=weeks_ago)
        week_end = week_start + timedelta(days=7)
        count = sum(
            1 for a in applications if week_start <= a.date_applied < week_end
        )
        weekly.append({"week_start": week_start, "count": count})
    max_weekly = max((w["count"] for w in weekly), default=0)
    for week in weekly:
        week["bar_percent"] = (
            round(100 * week["count"] / max_weekly) if max_weekly else 0
        )

    return render_template(
        "stats.html",
        total=total,
        active=active,
        in_interview_or_offer=in_interview_or_offer,
        applied_this_week=weekly[-1]["count"] if weekly else 0,
        status_counts=status_counts,
        weekly=weekly,
    )


def _seed_demo_data():
    """Fill an empty database with sample applications for the live demo."""
    samples = [
        ("Google", "Software Engineer", "Interview", 2),
        ("Amazon", "Python Developer", "Screening", 9),
        ("Microsoft", "Backend Developer", "Applied", 1),
        ("Netflix", "Full Stack Developer", "Applied", 12),
        ("Spotify", "Data Engineer", "Offer", 14),
        ("Airbnb", "Software Engineer", "Rejected", 20),
    ]
    for company, role, status, days_ago in samples:
        db.session.add(
            Application(
                company=company,
                role=role,
                status=status,
                date_applied=date.today() - timedelta(days=days_ago),
            )
        )
    db.session.commit()


def _init_db():
    """Create tables; seed demo data on the deployed demo if empty."""
    with app.app_context():
        db.create_all()
        # create_all() never alters an existing table, so add columns
        # introduced after Day 1 by hand (SQLite supports ADD COLUMN).
        columns = {
            c["name"] for c in inspect(db.engine).get_columns("application")
        }
        if "last_follow_up_date" not in columns:
            with db.engine.begin() as conn:
                conn.execute(
                    text(
                        "ALTER TABLE application "
                        "ADD COLUMN last_follow_up_date DATE"
                    )
                )
        if Application.query.count() == 0 and (
            os.environ.get("VERCEL") or os.environ.get("SEED_DEMO")
        ):
            _seed_demo_data()


_init_db()


class _StripApiPrefix:
    """Restore the original path on Vercel.

    vercel.json rewrites every request to the /api/index function and
    passes the original path as the ``__path`` query parameter (the
    rewrite itself would otherwise lose it, sending every page to
    the home route). Put that path back into PATH_INFO and remove
    the helper parameter before Flask routes the request.
    """

    def __init__(self, wsgi_app):
        self.wsgi_app = wsgi_app

    def __call__(self, environ, start_response):
        from urllib.parse import parse_qsl, urlencode

        params = parse_qsl(environ.get("QUERY_STRING", ""), keep_blank_values=True)
        original = [v for k, v in params if k == "__path"]
        if original:
            environ["PATH_INFO"] = "/" + original[0].lstrip("/")
            environ["QUERY_STRING"] = urlencode(
                [(k, v) for k, v in params if k != "__path"]
            )
        else:
            path = environ.get("PATH_INFO", "")
            if path.startswith("/api/index"):
                environ["PATH_INFO"] = path[len("/api/index"):] or "/"
        return self.wsgi_app(environ, start_response)


app.wsgi_app = _StripApiPrefix(app.wsgi_app)

if __name__ == "__main__":
    app.run(debug=True)

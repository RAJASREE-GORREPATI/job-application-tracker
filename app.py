"""Job Application Tracker — a Flask app to track job applications.

Built one piece at a time. Day 1: project skeleton, database model,
list applications, and add a new application.
"""

from datetime import date

from flask import Flask, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///applications.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# The stages an application moves through.
STATUSES = ["Applied", "Screening", "Interview", "Offer", "Rejected", "Withdrawn"]


class Application(db.Model):
    """One job application."""

    id = db.Column(db.Integer, primary_key=True)
    company = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Applied")
    date_applied = db.Column(db.Date, nullable=False, default=date.today)
    job_url = db.Column(db.String(500))
    notes = db.Column(db.Text)

    def __repr__(self):
        return f"<Application {self.company} - {self.role} ({self.status})>"


@app.route("/")
def index():
    """List all applications, most recent first."""
    applications = (
        Application.query.order_by(Application.date_applied.desc()).all()
    )
    return render_template("index.html", applications=applications)


@app.route("/add", methods=["GET", "POST"])
def add_application():
    """Add a new application."""
    if request.method == "POST":
        application = Application(
            company=request.form["company"].strip(),
            role=request.form["role"].strip(),
            status=request.form.get("status", "Applied"),
            job_url=request.form.get("job_url", "").strip() or None,
            notes=request.form.get("notes", "").strip() or None,
        )
        db.session.add(application)
        db.session.commit()
        return redirect(url_for("index"))
    return render_template("add.html", statuses=STATUSES)


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)

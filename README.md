# 🎯 Job Application Tracker

> Stop losing track of your job hunt in a messy spreadsheet.
> One clean dashboard for every application, interview, and offer.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Status](https://img.shields.io/badge/status-actively%20building-brightgreen)

### 🚀 Live demo: https://job-application-tracker-brown-two.vercel.app

**Job Application Tracker** is a lightweight web app that helps job
seekers organize their entire search: which companies you've applied to,
where each application stands, and what needs a follow-up — all in one
place.

This project is being built **in public, one piece at a time** — a new
feature lands every day. Watch it grow. 🌱

---

## ✨ What it does

| Feature | Status |
| --- | --- |
| Add an application (company, role, status, job URL, notes) | ✅ Done |
| List applications, most recent first | ✅ Done |
| Status pipeline: Applied → Screening → Interview → Offer | ✅ Done |
| Edit / delete an application | ✅ Done |
| Search by company or role, filter by status | ✅ Done |
| Stats dashboard (applications per status, per week) | ✅ Done |
| Follow-up reminders for stale applications | ✅ Done |
| CSV export (all applications, or just the filtered list) | ✅ Done |
| Automated tests (pytest) | ✅ Done |
| Detail page with notes timeline | 🔜 Coming |
| Sign up / log in (hashed passwords) | 🔜 Coming |
| Per-user applications + demo account | 🔜 Coming |

## 🚀 Run it locally

```bash
git clone https://github.com/RAJASREE-GORREPATI/job-application-tracker.git
cd job-application-tracker
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

## 🧪 Run the tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

43 tests cover the core add/edit/delete flow, search & filter, the
stats dashboard, follow-up reminders, and CSV export.

## 🛠️ Tech stack

- **Backend:** Python + Flask
- **Database:** SQLite via Flask-SQLAlchemy
- **Frontend:** Jinja2 templates, hand-written CSS (no framework bloat)

## 📁 Project structure

```
job-application-tracker/
├── app.py              # Flask app, database model, routes
├── requirements.txt    # Python dependencies
├── requirements-dev.txt # Test dependencies (pytest)
├── pytest.ini          # Pytest configuration
├── tests/
│   ├── test_applications_crud.py # Core add/edit/delete tests
│   ├── test_search_filter.py  # Search & filter tests
│   ├── test_stats.py          # Stats dashboard tests
│   ├── test_reminders.py      # Follow-up reminder tests
│   ├── test_csv_export.py     # CSV export tests
│   └── test_vercel_routing.py # Live-demo routing tests
└── templates/
    ├── base.html       # Shared layout
    ├── index.html      # Application list
    ├── add.html        # Add-application form
    ├── edit.html       # Edit-application form
    ├── stats.html      # Stats dashboard
    └── reminders.html  # Follow-up reminders
```

## 📅 Build log

- **Day 1** — Project skeleton: Flask app, SQLite database with an
  `Application` model, list page, and add-application form.
- **Day 2** — Edit and delete: pre-filled edit form (including date
  applied), POST-only delete with a confirmation prompt, and shared
  form validation for add/edit.
- **Day 3** — Search and filter: search applications by company or
  role (case-insensitive), filter by pipeline status, combine both,
  with a result count, clear-filters link, and a friendly empty
  state. Covered by pytest tests in `tests/`.
- **Day 4** — Stats dashboard at `/stats`: summary cards (total,
  still active, interview/offer, applied this week), a pipeline
  bar chart per status, and applications per week for the last
  8 weeks. Covered by pytest tests in `tests/test_stats.py`.
- **Day 5** — Follow-up reminders at `/reminders`: active applications
  (Applied / Screening / Interview) with no follow-up for 7+ days,
  longest-waiting first, a reminder banner on the home page, and an
  "I followed up" button that records today's date and clears the
  reminder. Covered by pytest tests in `tests/test_reminders.py`.
- **Day 6** — CSV export at `/export.csv`: download every application
  (company, role, status, dates, job URL, notes) as a spreadsheet-ready
  CSV, or filter/search first and export just that slice. Formula-like
  cells are neutralised so the file is safe to open in Excel/Sheets.
  Covered by pytest tests in `tests/test_csv_export.py`.
- **Day 7** — Automated tests, completed: core add/edit/delete tests
  (validation, ordering, POST-only delete, 404s) joined the existing
  search/stats/reminders/CSV suites for 43 tests in total, with a
  `requirements-dev.txt` and `pytest.ini` so the suite runs with one
  command.

## 💡 Why I built this

Job hunting generates chaos: dozens of applications across LinkedIn,
company portals, and referrals, each at a different stage. This tracker
keeps the whole pipeline visible so nothing slips through the cracks —
and building it daily keeps my Python/Flask skills sharp.

---

⭐ If you find this useful, a star means a lot. Suggestions and issues
are welcome!

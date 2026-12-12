# AquaTrack – Smart Water Usage Tracker

AquaTrack is a full-stack household water monitoring and conservation analytics web application built with **Python Django**, **SQLite**, **HTML**, **CSS**, **JavaScript**, and **Chart.js**.

---

## Features
- **Dashboard**: Real-time totals (Today, Weekly, Monthly, All-Time), Daily Usage Goal progress meter, Water-Saving Progress, Goal Exceeded alerts, Recent Records, and interactive Chart.js charts.
- **Add Water Usage**: Validated form with Litres, Date, Category (`Bathing`, `Cooking`, `Washing`, `Cleaning`, `Gardening`, `Other`), Description, and one-click Quick Presets.
- **Usage History**: Full table of saved records with search, category & date-range filters, pagination, Edit modal, and Delete confirmation modal.
- **Analytics**: Daily, Weekly, Monthly, Category-wise charts, Current Month vs Previous Month comparison chart, and 30-day usage trends.
- **Water Saving Tips**: Analyzes actual saved usage to identify high-consumption categories, estimate monthly savings, and display tailored conservation suggestions.
- **Goal Management & Settings**: Update daily water usage limit, household size, household name, and early-warning alert threshold.

---

## Project Structure
```text
my project/
├── aquatrack/              # Django project config (settings, urls, wsgi, asgi)
├── tracker/                # Main app (models, forms, services, views, urls, tests)
├── templates/              # Base layout and page templates
├── static/                 # CSS design system, interactive JS, Chart.js logic
├── .env                    # Local environment variables
├── .env.example            # Template for .env
├── db.sqlite3              # SQLite database (created automatically after migrate)
├── manage.py
└── requirements.txt
```

---

## Beginner-Friendly Setup Guide (Windows / SQLite)

### Step 1: Install Python Dependencies
```powershell
python -m pip install -r requirements.txt
```

### Step 2: Create and Apply Database Migrations
SQLite requires no separate database server or password setup. Simply run:
```powershell
python manage.py makemigrations tracker
python manage.py migrate
```
This automatically creates `db.sqlite3` in your project folder.

### Step 3: Run Automated Tests
```powershell
python manage.py test
```

### Step 4: Run the Development Server
```powershell
python manage.py runserver
```
Open your browser and visit `http://127.0.0.1:8000/`.

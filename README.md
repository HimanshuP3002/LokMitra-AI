# LokMitra AI

LokMitra AI is a Django web application for a citizen-facing service portal. The current application includes a landing page, registration with email one-time-password (OTP) verification and Cloudflare Turnstile, login, and a citizen dashboard. User account records are stored in MongoDB; Django's built-in admin, sessions, and supporting tables use SQLite by default.

> **Project status:** This README describes the code currently in this repository. The project has additional page templates, but only the routes listed below are currently connected in `main/urls.py`.

## Features

- Landing page and citizen-facing templates
- Registration protected by Cloudflare Turnstile and email OTP verification
- Login with Django password hashing
- MongoDB storage for registered users and serial-number counters
- Django sessions and built-in admin site
- Static CSS, JavaScript, and image assets, with a Tailwind source app

## Technology

| Area | Technology |
| --- | --- |
| Web framework | Django 6.1.3 |
| Account database | MongoDB via PyMongo |
| Django default database | SQLite (`db.sqlite3`) |
| CAPTCHA | Cloudflare Turnstile via `dj-turnstile` |
| Styling | Django Tailwind and static CSS |
| Email OTP | Django SMTP email backend |

## Requirements

- Python and pip, with a Python version supported by the pinned Django release
- MongoDB running locally at `mongodb://localhost:27017/` (the current connection is configured in `main/models.py`)
- SMTP credentials for delivering registration OTP messages
- Cloudflare Turnstile site and secret keys for the registration form

The exact pinned Python dependencies are in [`requirements.txt`](requirements.txt). Install them all with the command below. The main application dependencies include Django, PyMongo, `dj-turnstile`, and `django-tailwind`; the pinned file also includes supporting and utility packages.

## Setup

### 1. Get the project

```bash
git clone https://github.com/HimanshuP3002/LokMitra-AI.git
cd LokMitra-AI
```

If you already have a local copy, open a terminal in the project directory instead.

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure the local services and credentials

Start MongoDB and make sure it accepts connections at `localhost:27017`. The application creates and uses the `LokMitra_Users` database, with `Users` and `Counters` collections.

Registration also needs a working SMTP account and Cloudflare Turnstile keys. The current settings are defined in `config/settings.py`; review the email, CAPTCHA, Django secret-key, and host/debug settings before running the site. Never put real credentials in a README, commit them to Git, or treat `config/old_settings.py` as active configuration: Django does not import that file automatically. Store secrets outside source control and configure Django to load them from your chosen secret store or environment before using real credentials.

### 5. Prepare the Django database

```bash
python manage.py migrate
```

This prepares Django's SQLite-backed built-in apps and session tables. User accounts are stored separately in MongoDB.

### 6. Start the development server

```bash
python manage.py runserver
```

Open <http://127.0.0.1:8000/> in a browser. The default Django admin is at <http://127.0.0.1:8000/admin/>. To create an admin account for that site, run:

```bash
python manage.py createsuperuser
```

## Current routes

| URL | Purpose |
| --- | --- |
| `/` | Landing page |
| `/register/` | Registration and email OTP flow |
| `/login/` | Login |
| `/citizen_dashboard/` | Citizen dashboard |
| `/admin/` | Django admin |

## Project layout

```text
config/                  Django settings and project URL configuration
main/                    Main app: views, forms, MongoDB access, routes
main/templates/          Django HTML templates
main/static/             App CSS, JavaScript, and images
theme/                   Tailwind app and source styles
requirements.txt         Pinned Python dependencies
manage.py                Django management entry point
```

## Data and account behavior

- MongoDB connection and account operations are currently implemented in `main/models.py` and point to a local MongoDB instance.
- Passwords are stored as Django password hashes, not as plain text.
- Registration OTP state is held in the Django session while verification is pending. OTP lifetime, resend delay, and attempt limit are configured in `config/settings.py`.
- SQLite is used for Django's built-in database by default. `db.sqlite3` is local development data and is excluded by `.gitignore`.

## Static files and styling

The app's static assets are in `main/static/`; Tailwind source styles are in `theme/static_src/src/`. Django serves static files during local development. For a production deployment, configure `DEBUG`, `ALLOWED_HOSTS`, HTTPS, and a production static-file server, then collect static files with:

```bash
python manage.py collectstatic --noinput
```

## Troubleshooting

- **MongoDB connection errors:** confirm MongoDB is running and reachable at `localhost:27017`.
- **OTP email is not delivered:** check the SMTP host, port, TLS settings, sender account, and provider credentials in your local configuration. Check the server output for the error.
- **Turnstile validation fails:** confirm the configured site key and secret key belong to the host where you are testing.
- **Django reports unapplied migrations:** run `python manage.py migrate`.
- **Static files look missing in production:** configure static-file serving and run `python manage.py collectstatic --noinput`.

## Security before publishing or deploying

The current `config/settings.py` contains inline credentials and development settings. The `.gitignore` rule for `config/old_settings.py` only ignores future untracked copies; it does not remove credentials already committed in `config/settings.py` or erase them from Git history. Before pushing or deploying, remove credentials from tracked files, move configuration to environment variables or a secret manager, rotate any credentials that may have been exposed, set a new production `SECRET_KEY`, set `DEBUG = False`, and configure `ALLOWED_HOSTS` and HTTPS security settings. Follow Django's deployment checklist for production hardening.

## License

No license file is currently included. Add a `LICENSE` file before redistributing this project if you want to grant reuse rights.

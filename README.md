# LokMitra AI

LokMitra AI is a Django-based citizen services portal. Its current user flow includes a landing page, account registration with email OTP and Cloudflare Turnstile verification, login, and a citizen dashboard.

## What it uses

| Component | Purpose |
| --- | --- |
| Django 6.1.3 | Web framework, routing, templates, sessions, and migrations |
| MongoDB and PyMongo | Citizen account and serial-number data |
| SQLite | Django session and framework data during development |
| `dj-turnstile` | Cloudflare Turnstile form verification |
| `django-tailwind` | Tailwind CSS integration |
| Django email backend | Registration OTP delivery over SMTP |

All pinned Python dependencies are listed in [`requirements.txt`](requirements.txt). Install the complete dependency set with `pip install -r requirements.txt`; it includes the packages above and supporting packages.

## Requirements

- Python and pip compatible with the versions pinned in `requirements.txt`
- MongoDB running at `localhost:27017`
- SMTP account credentials for sending registration OTPs
- Cloudflare Turnstile site and secret keys

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/HimanshuP3002/LokMitra-AI.git
cd LokMitra-AI
```

Or open a terminal in your existing project directory.

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Start MongoDB and configure credentials

Make sure MongoDB is accepting connections at `localhost:27017`. The application connects to this address in `main/models.py` and uses the `LokMitra_Users` database, with `Users` and `Counters` collections.

The registration flow also requires working SMTP and Turnstile credentials. Review `config/settings.py` before running the application. **Do not commit real secrets.** `config/old_settings.py` is ignored by Git, but Django does not load it automatically. Keep credentials outside tracked source files and configure Django to load them from environment variables or a secret manager.

### 5. Apply Django migrations

```bash
python manage.py migrate
```

This creates the SQLite database and tables used by Django. Citizen account records are stored in MongoDB.

### 6. Start the development server

```bash
python manage.py runserver
```

Visit <http://127.0.0.1:8000/>.

## Available routes

| URL | Description |
| --- | --- |
| `/` | Landing page |
| `/register/` | Registration and email OTP verification |
| `/login/` | Sign in |
| `/citizen_dashboard/` | Citizen dashboard for a signed-in session |

## Registration and account data

1. A visitor submits the registration form and completes Turnstile verification.
2. The application sends an OTP to the provided email address.
3. Registration details and OTP verification state are held in the Django session while verification is pending.
4. After verification, the account is saved to MongoDB. Passwords are stored using Django's password hashing utilities.
5. Login checks the submitted password against the stored hash and starts a Django session.

OTP expiration, resend delay, and attempt limit are configured in `config/settings.py`.

## Project structure

```text
config/                  Django project settings and root URL configuration
main/                    Application routes, views, forms, and MongoDB operations
main/templates/          Django HTML templates
main/static/             Application CSS, JavaScript, and images
theme/                   Tailwind app and source styles
requirements.txt         Pinned Python dependencies
manage.py                Django management commands
```

The repository contains additional page templates for future or unfinished sections. The routes above are the pages currently connected to the application.

## Static assets

Application assets are in `main/static/`; Tailwind source styles are in `theme/static_src/src/`. Django serves static assets with the development server. For a production deployment, configure a static-file host and collect the files with:

```bash
python manage.py collectstatic --noinput
```

## Troubleshooting

- **MongoDB connection error:** start MongoDB and confirm it is reachable at `localhost:27017`.
- **OTP email not received:** verify the SMTP host, port, TLS setting, sender account, and provider credentials in your local configuration.
- **Turnstile rejects the form:** check that the site key and secret key are a matching pair for the host you are using.
- **Django reports missing migrations:** run `python manage.py migrate`.
- **Static files are missing after deployment:** configure static-file hosting and run `python manage.py collectstatic --noinput`.

## Before publishing or deploying

The current settings file contains inline credentials and development configuration. Ignoring `config/old_settings.py` does not remove credentials from tracked files or from existing Git history. Before publishing or deploying, remove secrets from tracked files, rotate credentials that may have been exposed, set a new production `SECRET_KEY`, disable debug mode, configure allowed hosts, and enable HTTPS security settings. See Django's deployment checklist before exposing the application publicly.

## License

This repository does not currently include a license. Add a `LICENSE` file to define how others may use or redistribute the project.

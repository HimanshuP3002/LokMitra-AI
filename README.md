# LokMitra AI

LokMitra AI is a Django citizen services portal. The current working flow includes a landing page, registration with email OTP and Cloudflare Turnstile verification, login, and a citizen dashboard.

## Technology and dependencies

| Package or service | Use in this project |
| --- | --- |
| Python 3.12+ | Runtime for the pinned Django release |
| Django 6.1.3 | Web framework, templates, sessions, and migrations |
| PyMongo | Connects the account flow to MongoDB |
| MongoDB Community Server | Stores citizen accounts and serial-number counters |
| `dj-turnstile` | Turnstile field and server-side verification |
| `django-tailwind` | Tailwind integration for the theme app |
| SMTP | Sends registration OTP email |

The full pinned Python package list is [`requirements.txt`](requirements.txt). Install it with `python -m pip install -r requirements.txt`; the file includes both application packages and their supporting dependencies.

## Before you start

Install Python 3.12, 3.13, 3.14, or 3.15 and pip. Install and start MongoDB Community Server using the [official MongoDB installation guide](https://www.mongodb.com/docs/manual/installation/). The app currently connects to `mongodb://localhost:27017/` and uses the `LokMitra_Users` database.

For a local test of the registration page, you can use Cloudflare's [official Turnstile test keys](https://developers.cloudflare.com/turnstile/troubleshooting/testing/). For real email delivery through Gmail, use a dedicated app password rather than your normal account password. Google explains how to create one in its [App Passwords guide](https://support.google.com/accounts/answer/185833).

## Install and run locally

### 1. Clone the repository

```bash
git clone https://github.com/HimanshuP3002/LokMitra-AI.git
cd LokMitra-AI
```

If you already have the project, open a terminal in its root folder (the folder containing `manage.py` and `requirements.txt`).

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS or Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Use `.venv` for the Python environment. The `.env` file described below is a separate file for configuration values.

### 3. Install the pinned packages

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Create the project-root `.env` file

Create a plain-text file named `.env` in the same folder as `manage.py`. The filename must be exactly `.env`, not `.env.txt`. In VS Code, use **File → New Text File**, paste the template below, and save it as `.env` in the project root. In PowerShell, create the file with `New-Item -ItemType File -Path .env`; in macOS/Linux, use `touch .env`. If `.env` already exists as a folder, inspect it first; if it is an old virtual environment, deactivate it and rename it to `.venv` before creating the `.env` file. Do not delete a folder that contains files you need.

Generate a new Django key and paste its output in place of `replace-with-generated-key`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Use the following template for local development. Replace the email placeholders if you want to send real OTP email. The Turnstile values shown are Cloudflare's public test credentials; use your own dashboard credentials for a deployed site.

```dotenv
# Django
DJANGO_SECRET_KEY=replace-with-generated-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=
DJANGO_LANGUAGE_CODE=en-us
DJANGO_TIME_ZONE=Asia/Kolkata

# MongoDB
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DATABASE=LokMitra_Users

# Cloudflare Turnstile local test keys (never use test keys in production)
TURNSTILE_SITE_KEY=1x00000000000000000000AA
TURNSTILE_SECRET_KEY=1x0000000000000000000000000000000AA

# Email: SMTP example for Gmail. Use a Google App Password, not your account password.
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-google-app-password
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_TIMEOUT=20
DEFAULT_FROM_EMAIL="LokMitra AI <no-reply@example.com>"

# OTP policy
REGISTRATION_OTP_TTL_SECONDS=600
REGISTRATION_OTP_RESEND_SECONDS=60
REGISTRATION_OTP_MAX_ATTEMPTS=5

# Optional Tailwind executable name
NPM_BIN_PATH=npm
```

The `.gitignore` excludes `.env` so private values are not added to new commits. Keep `.env` on your computer or configure the same variables in your hosting provider's secret settings. Never paste real passwords, app passwords, Django keys, or Turnstile secret keys into the README or source code.

> **Current code limitation:** The current project does not load `.env`. Django reads its settings directly from `config/settings.py`, and the MongoDB URI is hard-coded in `main/models.py`. Therefore, creating the file above does **not** change the running application yet. This README-only change documents where configuration should go, as requested; making the values active requires wiring environment loading into the application code.

### 5. Start MongoDB

Start the MongoDB service installed in step 1. Confirm it is listening on `localhost:27017`. A MongoDB Atlas URI can be used instead of the local URI when the app is updated to read `MONGODB_URI` from configuration. The account model uses the `Users` and `Counters` collections.

### 6. Prepare Django's local database

```bash
python manage.py migrate
```

This creates `db.sqlite3` for Django's built-in session and framework tables. Citizen account records are stored in MongoDB.

### 7. Run the development server

```bash
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

## Routes currently connected

| Path | Page |
| --- | --- |
| `/` | Landing page |
| `/register/` | Registration and email OTP flow |
| `/login/` | Login |
| `/citizen_dashboard/` | Citizen dashboard for a signed-in session |
| `/roles_permission/` | Restricted user directory and role management |

## User roles

The role management page reads registered accounts from MongoDB and supports two roles: `user` (shown as Citizen) and `admin` (Administrator). Only signed-in administrators can open `/roles_permission/`. Newly registered accounts default to `user`; older records without a `Role` field are also treated as `user`.

To bootstrap the first role manager, register the account, then set its email in the server environment before starting Django.

**Windows PowerShell:**

```powershell
$env:LOKMITRA_ROLE_MANAGERS = "your-registered-email@example.com"
python manage.py runserver
```

**macOS or Linux:**

```bash
export LOKMITRA_ROLE_MANAGERS="your-registered-email@example.com"
python manage.py runserver
```

Use a comma-separated list to bootstrap more than one manager. The bootstrap email remains an administrator while it is in this environment variable. Other users promoted to `admin` are stored with that role in MongoDB and can manage roles after signing in. Do not put this setting in `.env` unless the app has been configured to load that file; the current settings module reads it from the process environment.

## Registration flow and data

1. A visitor completes the registration form and Turnstile challenge.
2. Registration details are held in the Django session while the email OTP is verified.
3. After successful verification, the account and serial number are saved to MongoDB.
4. Passwords are stored as Django password hashes.
5. Login verifies the submitted password against the stored hash and creates a Django session.

OTP expiration, resend delay, and maximum attempts are set in `config/settings.py`.

## Project layout

```text
config/                  Django settings and root URL configuration
main/                    Views, forms, routes, and MongoDB account operations
main/templates/          Django HTML templates
main/static/             CSS, JavaScript, and images
theme/                   Tailwind app and source styles
requirements.txt         Pinned Python dependencies
manage.py                Django management commands
```

The repository includes additional templates for sections that are not yet connected to routes. The route table above reflects the current application entry points.

## Static assets

Application assets are in `main/static/`. Tailwind source files are in `theme/static_src/src/`. To prepare static assets for a production static-file host, run:

```bash
python manage.py collectstatic --noinput
```

The current Tailwind setting uses a Windows-specific npm path in `config/settings.py`; Tailwind build commands on another operating system may require changing that path.

## Production setup checklist

Before deployment:

1. Connect the application to a secured MongoDB deployment and keep its URI in the host's secret store.
2. Configure real Turnstile keys for the deployed hostname. Do not use the test keys from the local template.
3. Configure a production SMTP provider and store its credentials as secrets.
4. Set `DJANGO_DEBUG=False`, provide the production hostnames, and use a unique production Django secret key.
5. Serve the site over HTTPS and enable secure cookies and HTTPS redirect settings in Django.
6. Run migrations and `collectstatic`, then configure a production web server and static-file host.
7. Run Django's deployment checks and review the [deployment checklist](https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/).

These environment variables are not read by the current code until environment loading is implemented. Do not assume deployment secrets are active merely because they exist in the hosting dashboard.

## Security note

The current `config/settings.py` contains inline credentials and development settings. `.gitignore` does not remove secrets from files already committed or erase them from Git history. Rotate any real credentials that may have been exposed and remove them from tracked files before publishing. `config/old_settings.py` is ignored and is not automatically loaded by Django.

## License

No license file is included. Add a `LICENSE` file if you want to grant reuse or redistribution rights.

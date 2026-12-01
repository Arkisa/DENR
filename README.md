# DENR-EMB Sanitary Landfill Monitoring System

Web system for the DENR-EMB Sanitary Landfill Monitoring System. School/OJT project.

Built with Django, PostgreSQL and React. Everything runs from one server (`localhost:8000`).

## What's done

**Accounts**
- Sign-up page with live client-side validation and server-side validation in Django
- Password strength meter, show/hide toggle, Caps Lock warning, double-submit protection
- Custom Django user model: email login, `is_verified`, `is_active`, `is_staff`, `created_at`
- Case-insensitive unique emails (`Test@x.com` and `test@x.com` count as the same)
- **Email verification**: single-use token link that expires after 24 hours, with a resend option and a 60-second cooldown
- **Login**: verified accounts only; wrong password and unverified email show clear messages. The login page always shows, even if you are already logged in (it offers a "Continue" link and lets you switch accounts)
- Django admin to view and manage users and SLF profiles

**SLF Profile Registration (operator profile)**
- React form (dark green header, sidebar navigation) with live validation
- Operator ID is assigned by the server (for example `SLF-2026-001`, restarting at `001` each year)
- Date of registration is set by the server (Philippine time)
- Duplicate email detection (case-insensitive)
- Each profile records which account created it (`created_by`)
- Only logged-in, verified users can use the form and the API
- The top bar shows the logged-in email and a **Log out** button

## How it fits together

```
Browser ──> Django (localhost:8000)
              ├── /, /login/, /verify/...   Django templates (accounts app)
              ├── /slf-profile, /dashboard  the built React app (frontend/dist)
              ├── /api/...                  JSON API (operators app)
              └── PostgreSQL
```

The React app is built into static files by `npm run build`, and Django serves them. The browser talks to one address, so login cookies and CSRF just work.

## Tech stack

**Back end:** Python 3.14, Django 6.1, PostgreSQL 18, `psycopg`, `python-dotenv`

**Front end**
- Sign-up, verification and login pages: Django templates, one hand-written stylesheet (`style.css`), vanilla JavaScript (`register.js`), Inter font, inline SVG icons
- Operator form: React 18, React Router 6, built with Vite 5 (Node.js 18 or newer)

## Project structure

```
landfill_monitoring/
├── manage.py
├── run.ps1                 # build the frontend, migrate, start the server
├── requirements.txt
├── .env                    # your local settings (never committed)
├── .env.example
├── config/                 # Django settings and root URLs
├── accounts/               # sign-up, email verification, login
│   ├── models.py           # custom User + EmailVerificationToken
│   ├── forms.py            # RegisterForm and server-side validation
│   ├── views.py            # register, registered, verify, resend, login
│   ├── emails.py           # builds the token and sends the verification email
│   ├── templates/accounts/ # base, register, registered, verify, login
│   └── static/accounts/    # style.css, register.js, logo.svg
├── operators/              # SLF operator profile backend
│   ├── models.py           # SlfProfile (table: slf_profiles)
│   ├── views.py            # validation, API endpoints, auth checks
│   ├── urls.py             # /api/... routes
│   ├── frontend.py         # serves the built React app
│   ├── admin.py
│   ├── migrations/
│   └── tests.py
└── frontend/               # React app (Vite)
    └── src/
        ├── api.js          # backend calls (and optional demo mode)
        ├── components/     # Layout (header, sidebar, login check), Field, Icons
        ├── pages/          # SlfProfileRegistration, ComingSoon
        └── utils/          # validation.js
```

## Setup

You need Python 3.14, Node.js 18+ and PostgreSQL.

1. Open PowerShell in the `landfill_monitoring` folder and create a virtual environment:

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

2. Install the packages:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Create an empty PostgreSQL database named `denr_db` (pgAdmin: right-click Databases > Create > Database).

4. Create a file named `.env` next to `manage.py` (copy `.env.example`):

   ```
   DB_NAME=denr_db
   DB_USER=postgres
   DB_PASSWORD=your_postgres_password
   DB_HOST=localhost
   DB_PORT=5432
   EMAIL_MODE=console
   ```

   `.env` is in `.gitignore`. Never commit it.

5. Create an admin account (it is verified automatically):

   ```powershell
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. Start everything:

   ```powershell
   .\run.ps1
   ```

   `run.ps1` builds the React form, applies database migrations and starts the server. If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

## Running it

From the `landfill_monitoring` folder:

```powershell
.\run.ps1
```

| Address | What it is |
|---|---|
| http://localhost:8000/ | Sign-up |
| http://localhost:8000/login/ | Log in (then you land on the operator form) |
| http://localhost:8000/slf-profile | SLF Profile Registration form |
| http://localhost:8000/admin/ | Django admin (users, SLF profiles) |

Use `localhost`, not `127.0.0.1`. A login on one address is not shared with the other.

If you only changed Python code, you can skip the rebuild:

```powershell
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

If you changed anything in `frontend/`, run `.\run.ps1` again so the form is rebuilt. Restarting `runserver` alone does not update it.

## How email verification works

1. After sign-up, the account is created with `is_verified = False` and a random token (valid for 24 hours) is emailed as a link: `/verify/<token>/`.
2. Opening the link shows a **Verify my email** button. Verifying only happens when the button is clicked, so email scanners that pre-open links can't use up the token.
3. Clicking the button sets `is_verified = True` and deletes the token, so the link works only once.
4. Expired links show a **Send a new link** button. Resending replaces older links, so only the newest one works.
5. Accounts that are not verified cannot log in.

## Password rules

- 8 to 64 characters
- At least one uppercase letter, one lowercase letter, and one number
- Not only spaces
- Confirm password must match

## API

All endpoints are under `/api/`. Everything except the login page needs a logged-in, verified user (otherwise `401` with code `AUTH_REQUIRED`). `POST` requests need the CSRF token in the `X-CSRFToken` header (the React app does this automatically).

| Method | Path | What it does |
|---|---|---|
| GET | `/api/auth/me` | Returns `{ "email": ... }` for the logged-in user |
| POST | `/api/auth/logout` | Logs out |
| GET | `/api/operator-profile/next-id` | Returns `{ "operator_id": 3 }`, the next running number |
| POST | `/api/operator-profile` | Registers an SLF profile |

**`POST /api/operator-profile`** takes this JSON and maps it to the `slf_profiles` table:

| JSON key | Saved in column | Notes |
|---|---|---|
| `name_of_operator` | `name_of_operator` | required |
| `client_type` | `client_type` | `LGU`, `Private` or `Others` |
| `address_street`, `address_brgy`, `address_municipality_city`, `address_province` | `address` | joined as `Street, Barangay, City, Province`; street is optional |
| `date_established` | `date_established` | `YYYY-MM-DD`, not in the future |
| `email_add` | `email_address` | lowercased, must be unique |
| `contact` | `contact_number` | PH mobile or landline |
| `geotag` | `latitude`, `longitude` | `"10.3157, 123.8854"` is split into two columns |
| `ceo_owner_pres` | `ceo_owner_president` | required |
| `name_of_pco_representative` | `pco_authorized_representative` | required |

The server also fills in `operator_id` (like `SLF-2026-001`), `date_of_registration` and `created_by`.

Responses:
- `201` with `{ "operator_id": 3, "operator_code": "SLF-2026-003", "date_of_registration": "2026-12-01" }`
- `400` with `{ "detail": { "message": "...", "errors": { field: message } } }` for invalid input
- `401` when not logged in
- `409` with `{ "detail": { "code": "EMAIL_EXISTS", "message": "..." } }` for a duplicate email

## Database

- `accounts_user` and `accounts_emailverificationtoken` belong to the sign-up and login system.
- `slf_profiles` holds the operator profiles (columns match `denr_landfill_db.sql`, plus a nullable `created_by` pointing to `accounts_user`).
- Tables are created by Django migrations (`python manage.py migrate`).
- If `slf_profiles` already exists because you imported `denr_landfill_db.sql`, run `python manage.py migrate --fake-initial` once instead.
- The `users` table in `denr_landfill_db.sql` is not used. Logins use `accounts_user`.
- Email uniqueness is checked in the Django code. To also enforce it in the database:

  ```sql
  CREATE UNIQUE INDEX slf_profiles_email_lower_uq ON slf_profiles (lower(email_address));
  ```

## Tests

```powershell
python manage.py test operators
```

These cover the operator API (validation, IDs, duplicate emails), login and access control, and CSRF. They use a temporary database, so your data is untouched.

## Working on the frontend

The normal way is to edit files in `frontend/` and run `.\run.ps1`.

For faster edits with live reload, run Django and Vite separately:

1. Add to `.env`: `FRONTEND_URL=http://localhost:5173`
2. In `frontend/.env`: `VITE_BACKEND_URL=http://localhost:8000`
3. Start Django (`python manage.py runserver`), then in `frontend/` run `npm run dev` and open http://localhost:5173.

Demo mode (browser only, no backend): put `VITE_USE_MOCK=true` in `frontend/.env`. Saved profiles are kept in the browser's localStorage.

## Email modes

Set `EMAIL_MODE` in `.env`:

| Mode | What happens | Use for |
|---|---|---|
| `console` (default) | The verification email is printed in the `runserver` terminal. Copy the link from there. | Development and testing |
| `smtp` | The email is really sent through an SMTP server (set up for Gmail by default). | Real delivery |

For `smtp` mode, add these to `.env` (Gmail needs 2-Step Verification and an [app password](https://myaccount.google.com/apppasswords), not your normal password):

```
EMAIL_MODE=smtp
EMAIL_HOST_USER=yourgmail@gmail.com
EMAIL_HOST_PASSWORD=your_16_character_app_password
DEFAULT_FROM_EMAIL=yourgmail@gmail.com
```

The link in the email points to the address the site is served from. During local development that is `localhost`, so it only opens on the same computer.

## Notes

- Accounts created with `createsuperuser` are verified automatically.
- Any verified account can register SLF profiles. There are no roles or permissions yet.
- The sidebar pages other than SLF Profile Registration (Dashboard, Report Submission, Hauler pages, Databases) are "Coming soon" placeholders.
- Use an incognito window for test sign-ups to avoid session clashes with your admin login.
- Django's built-in server is for development only.

## Next steps

- Roles and permissions (for example, only DENR staff can register SLF profiles)
- Dashboard, report submission, hauler profile and vehicle pages
- Deployment setup (gunicorn, whitenoise, environment variables for secrets, secure cookies)
- Move `SECRET_KEY` into `.env` before deploying
- Real email service for production instead of a personal Gmail
- Agree on one password policy with the group (the server currently checks fewer rules than the sign-up form)

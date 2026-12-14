# Suraksha Vaccination Centre API

> **PYTHONANYWHERE LIVE API ROOT — PLACEHOLDER**  
> `REPLACE THIS LINE WITH YOUR PYTHONANYWHERE API ROOT AFTER DEPLOYMENT`

**M5-A1 · Section C · Django REST Framework · SQLite**

This repository presents a focused REST API for managing vaccination slots and bookings at Suraksha Vaccination Centre. It was built for the assessment workflow and is ready for local review and manual deployment by the project owner.

---

## 1. Client problem

Suraksha needs a reliable way to publish vaccination availability and accept bookings without exceeding each session's capacity. Staff also need controlled access to booking records, cancellation tools, and a revenue summary. Booking totals must follow the centre's vaccine pricing rules consistently.

## 2. Proposed solution

A Django REST Framework API exposes public slot discovery and booking creation, while staff-only endpoints manage bookings and view revenue. The server calculates every booking amount, tracks remaining seats from active bookings, and releases capacity when a booking is cancelled.

### Project overview

- **API framework:** Django REST Framework with ModelViewSets and a router
- **Data store:** SQLite
- **Authentication:** DRF token authentication, followed by session authentication
- **API version root:** `/api/v1/`
- **API documentation/testing:** Postman collection included in `postman/`
- **Web interface:** DRF browsable API for development and demonstration

### Features

- Paginated slot list (three slots per page), type filter, and date/seat ordering.
- Live `seats_left` values that count only bookings with status `booked`.
- Public booking creation with server-side pricing and capacity validation.
- Maximum of four people per booking and 10-digit phone validation.
- Staff-only booking reads/updates/deletes, slot management, and revenue summary.
- Cancellation frees seats immediately and removes that booking's revenue.
- Standardized JSON error responses and repeatable assessment seed data.

### Business rules

| Vaccine type | Price rule |
|---|---|
| Type 1 — Flu | Rs. 900 per person |
| Type 2 — Child | Rs. 1,500 for the first person; Rs. 1,200 per additional person |
| Type 3 — Travel | Rs. 2,500 per person; 10% off the vaccine total for quantity 3 or more |
| Home visit | Add Rs. 400 once per booking |

All prices use `Decimal` and are calculated by the API. The submitted `amount` is ignored because it is read-only. A booking can contain 1–4 people and must fit within the selected slot's remaining capacity. Cancelled bookings consume no seats and contribute no revenue.

**Where to change business rules:** update `vaccination/pricing.py`. The home visit amount is the `Decimal("400.00")` addition in `calculate_amount()`; change that value to revise the fee. Vaccine rates and the travel discount are in the same function. The maximum booking quantity and validation messages are in `vaccination/serializers.py`.

---

## 3. API reference

All API paths below are relative to the API root. Local root: `http://127.0.0.1:8000`.

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | `/api/v1/slots/` | Public | List slots; supports `page`, `type`, and `ordering` |
| GET | `/api/v1/slots/<id>/` | Public | Retrieve slot details and available seats |
| POST, PUT, PATCH, DELETE | `/api/v1/slots/` and `/api/v1/slots/<id>/` | Staff | Create and manage slots |
| POST | `/api/v1/bookings/` | Public | Create a booking; amount is calculated by the API |
| GET | `/api/v1/bookings/` | Staff | List bookings |
| GET, PUT, PATCH, DELETE | `/api/v1/bookings/<id>/` | Staff | Retrieve or manage a booking; PATCH status to `cancelled` to cancel |
| GET | `/api/v1/summary/` | Staff | Revenue and booking counts for all three types |
| POST | `/api/token/` | Public credentials | Obtain a DRF authentication token |
| `/admin/` | Django staff | Staff | Django admin for slots and bookings |

Examples:

```text
GET /api/v1/slots/?page=2
GET /api/v1/slots/?type=2&ordering=-seats
PATCH /api/v1/bookings/2/    {"status":"cancelled"}
```

Staff requests send `Authorization: Token <token>`. Public slot reads and booking creation do not require a token.

## 4. Browsable API screenshot

**Screenshot placeholder — capture the local or deployed browsable API and add it here. No screenshot or live URL has been supplied.**

<!-- Replace this placeholder after capturing a real screenshot. Suggested file: docs/images/browsable-api.png -->

`[Browsable API screenshot to be added after capture]`

---

## 5. Run locally on Windows

From the repository root (the directory containing `manage.py`):

```powershell
py -3 -m venv venv
venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Set configuration in the PowerShell session. The application reads environment variables directly; it does not automatically load `.env` files.

```powershell
$env:SECRET_KEY = "your-private-random-secret"
$env:DEBUG = "True"
$env:ALLOWED_HOSTS = "localhost,127.0.0.1"
```

Then create the local SQLite database and assessment data:

```powershell
python manage.py makemigrations vaccination
python manage.py migrate
python manage.py seed_data
python manage.py set_staff_password
python manage.py check
python manage.py test vaccination
python manage.py runserver
```

The password command prompts securely for a `staff_demo` password. Alternatively, set `STAFF_DEMO_PASSWORD` in the environment before running it. The seed command creates the six assessment slots and a staff account without hardcoding a password; it creates no bookings.

### Environment variables

| Variable | Purpose | Local default/example |
|---|---|---|
| `SECRET_KEY` | Django signing and security secret; keep private | Set a private random value |
| `DEBUG` | Enable/disable Django debug mode | `False` by default; use `True` only for local development |
| `ALLOWED_HOSTS` | Comma-separated allowed hostnames | `localhost,127.0.0.1` |
| `STAFF_DEMO_PASSWORD` | Optional password input for the staff password command/seed | Leave unset to use the secure prompt |

`.env.example` documents these names with placeholders only. Never commit `.env` or real credentials.

## 6. Postman assessment walkthrough

Import [`postman/Suraksha_API.postman_collection.json`](postman/Suraksha_API.postman_collection.json) into Postman. Set the collection variables:

| Variable | Example |
|---|---|
| `base_url` | `http://127.0.0.1:8000` |
| `token` | Leave empty; Q9 saves it automatically |
| `staff_username` | `staff_demo` |
| `staff_password` | The password you set locally |

Run requests in collection order, Q1 through Q11. Q6, Q7, and Q8 intentionally expect validation errors. Q9 first verifies anonymous access is denied, obtains the token, and then verifies staff access. Q10 cancels booking 2, created by Q4. Q11 checks the summary after cancellation. Reset the local database and seed again before repeating the full sequence.

## 7. Repository contents and safety

```text
suraksha-vaccination-api/
├── manage.py
├── requirements.txt
├── .gitignore
├── .env.example
├── suraksha/
├── vaccination/
│   ├── pricing.py
│   ├── migrations/
│   └── management/commands/
└── postman/Suraksha_API.postman_collection.json
```

`.gitignore` excludes virtual environments, `.env` files, Python cache files, and SQLite databases. The `.env.example` file contains only placeholder values. Keep this project directory as the Git repository root; do not initialize or publish the broader coursework workspace.

SQLite works for this assessment and local demonstration. Its `select_for_update()` does not provide row-level locking, so a high-concurrency production booking service should use a database with row locks.

---

## 8. 15-minute presentation guide

| Time | Topic | Talking points |
|---:|---|---|
| 0:00–1:00 | Introduction | Introduce the client and the vaccination booking use case. |
| 1:00–3:00 | Client problem | Explain capacity tracking, consistent pricing, staff access, and cancellation needs. |
| 3:00–5:00 | Architecture | Show Django, DRF, SQLite, the `suraksha` project, and `vaccination` app. |
| 5:00–8:00 | Business rules | Walk through vaccine prices, the one-time home fee, travel discount, and booking limits. Point to `vaccination/pricing.py`. |
| 8:00–11:00 | API demonstration | Show slot filtering/pagination, create a booking, then demonstrate a validation response. |
| 11:00–13:00 | Staff workflow | Obtain a token, list bookings, cancel a booking, and show seats/revenue update. |
| 13:00–14:00 | Postman and tests | Show the Q1–Q11 collection and summarize automated checks. |
| 14:00–15:00 | Wrap-up | Recap client value, mention the browsable API screenshot/live root placeholders, and invite questions. |

---

**Deployment status:** not deployed. Replace the live API root placeholder and add a real browsable API screenshot after you complete deployment and capture it.

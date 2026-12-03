# Heat Shield

AI-assisted heatwave support coordination prototype developed for **COM6402 Agile Programming**: a decoupled Flask REST API, Django staff dashboard, and SQLite database for managing resident support requests and cooling-centre bookings across Bolton, Farnworth, and Horwich, with human-reviewed AI triage. **Fictional data only.**

---

## 1. Project Overview & Architecture

Heat Shield uses a decoupled two-tier client–server architecture separating operational data rules from the staff-facing web interface:

- **Flask REST API (`api/`)**: Organised in a clean **Model–View–Controller (MVC)** structure (`models/`, `views/`, `services/`, `controllers/`), backed by **SQLite** via Flask-SQLAlchemy (`sqlite:///heatshield.db`, stored under `instance/heatshield.db` by default). It runs on `http://127.0.0.1:5000`, exposes JSON endpoints under `/api`, and serves interactive OpenAPI / Swagger documentation via **Flasgger** at `http://127.0.0.1:5000/apidocs`.
- **Django Staff Dashboard (`frontend/`)**: Built with **Django 6** and **Bootstrap 5** (`config/`, `dashboard/`), running on `http://127.0.0.1:8000`. The dashboard maintains no domain models of its own; instead, `dashboard/api_client.py` communicates with the Flask backend strictly over HTTP using the `HEATSHIELD_API_URL` setting (defaulting to `http://127.0.0.1:5000/api`), gracefully displaying an offline banner if the API is unreachable.

---

## 2. Implemented Features (Sprint 1 & Sprint 2)

- **Support Request Management**:
  - Create resident support requests categorised under `Welfare`, `Cooling Space`, or `Practical Assistance` across `Bolton`, `Farnworth`, and `Horwich` with `low`, `medium`, or `high` priority.
  - Combined keyword search and multi-criteria filtering (`q`, `category`, `priority`, `area`, `status`) alongside live summary counters (Total, Outstanding, Completed, Confirmed Bookings).
  - Inline status progression (`new` → `in_progress` → `completed`).
- **Cooling Centre Capacity Tracking & Slot-Based Bookings**:
  - Automatic seeding of local cooling centres on first startup (`Bolton Community Centre`, `Farnworth Library Hall`, and `Horwich Leisure Hall`).
  - Slot-based booking allocation (`morning`, `afternoon`, `all_day`) enforcing one active confirmed booking per support request, open-centre checks, and real-time capacity validation (`409 Conflict` when full or closed).
- **Cooling Centre Closures & Manual Booking Reassignment**:
  - Staff controls to close or reopen cooling centres (`PATCH /api/centres/<id>`).
  - Automatic dashboard **Closure Alert** warning banners and row highlights whenever confirmed bookings belong to a closed cooling centre.
  - Inline manual booking reassignment (`PATCH /api/bookings/<id>`) allowing staff to move affected bookings to an alternative open centre, as well as booking cancellation and reconfirmation.
- **Human-in-the-Loop AI Triage**:
  - Staff can submit a request description for AI triage (`POST /api/triage`) to receive a suggested category, priority, and rationale.
  - Suggestions are held temporarily as a draft in the Django session (`triage_draft`) rather than persisted automatically, requiring explicit human review and confirmation before clicking **Add**.

### REST API Endpoints Summary

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health check (`{"status": "ok"}`) |
| `GET` | `/api/requests` | List support requests (optional query filters: `category`, `area`, `priority`, `status`) |
| `POST` | `/api/requests` | Create a new support request |
| `GET` | `/api/requests/<request_id>` | Retrieve a single support request by ID |
| `PATCH` | `/api/requests/<request_id>` | Partially update a support request (e.g. `status`, `priority`, `category`) |
| `POST` | `/api/triage` | Generate an AI / rule-based triage suggestion (`category`, `priority`, `rationale`) |
| `GET` | `/api/centres` | List cooling centres (optional query filters: `area`, `status`) |
| `GET` | `/api/centres/<centre_id>` | Retrieve a single cooling centre by ID |
| `PATCH` | `/api/centres/<centre_id>` | Update cooling centre operational status (`open` or `closed`) |
| `GET` | `/api/bookings` | List bookings (optional query filters: `centre_id`, `request_id`, `booking_date`, `status`) |
| `POST` | `/api/bookings` | Create a cooling-centre booking with capacity and open-status validation |
| `PATCH` | `/api/bookings/<booking_id>` | Update booking status (`Confirmed` / `Cancelled`) or reassign `centre_id` |
| `GET` | `/apidocs` | Interactive Flasgger / Swagger UI documentation |

---

## 3. Prerequisites & Setup

- **Python 3.11+** (tested up to Python 3.14) and `pip`.
- Two dependency manifests are maintained in the repository:
  - `./requirements.txt` — root dependencies for the Flask REST API and `pytest` suite (`flask`, `flasgger`, `flask-sqlalchemy`, `pytest`, `django`, `requests`).
  - `./frontend/requirements.txt` — pinned dependencies for the Django Staff Dashboard (`Django==6.1.3`, `requests==2.34.2`, and sub-dependencies).

### Step 1 — Clone the Repository

```bash
git clone https://github.com/sahradordete/heatshield.git
cd heatshield
```

### Step 2 — Set Up the Flask Backend Virtual Environment (`.venv`)

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
deactivate
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
deactivate
```

### Step 3 — Set Up the Django Frontend Virtual Environment (`frontend/venv`)

**Windows (PowerShell):**
```powershell
cd frontend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..
```

**macOS / Linux:**
```bash
cd frontend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd ..
```

---

## 4. Running Both Servers Together (Flask + Django)

Open **two separate terminal windows** starting from the `heatshield` repository root.

### Terminal 1 — Flask REST API (Port 5000)

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\Activate.ps1
python api/app.py
```

**macOS / Linux:**
```bash
source .venv/bin/activate
python3 api/app.py
```

Once running, the SQLite database tables and three seed cooling centres are initialised automatically:
- **API Base URL**: http://127.0.0.1:5000/api (health check: http://127.0.0.1:5000/api/health)
- **Swagger / OpenAPI UI**: http://127.0.0.1:5000/apidocs

### Terminal 2 — Django Staff Dashboard (Port 8000)

Run `python manage.py migrate` once before starting the server so Django creates its local session table (required to store Human-in-the-Loop `triage_draft` suggestions across requests).

**Windows (PowerShell):**
```powershell
cd frontend
.\venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py runserver
```

**macOS / Linux:**
```bash
cd frontend
source venv/bin/activate
python3 manage.py migrate
python3 manage.py runserver
```

- **Staff Dashboard URL**: http://127.0.0.1:8000

> **Optional Environment Variables:**
> - `DATABASE_URL` (Flask): Override the SQLite URI (defaults to `sqlite:///heatshield.db`).
> - `HEATSHIELD_API_URL` (Django): Override the backend API base URL (defaults to `http://127.0.0.1:5000/api`).
> - `DJANGO_ALLOWED_HOSTS` (Django): Comma-separated hostnames (defaults to `*`; `CSRF_TRUSTED_ORIGINS` also supports VS Code Dev Tunnels `https://*.devtunnels.ms`).

---

## 5. Running the Automated Test Suites

### Backend Test Suite (`pytest`)

Run from the **repository root** (`heatshield/`) with the root `.venv` activated. Setting `PYTHONPATH=api` ensures Python resolves the MVC modules inside `api/` cleanly when invoked from the root directory. All backend tests execute against an isolated in-memory SQLite database (`sqlite:///:memory:`).

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = "api"
pytest -v
```

**macOS / Linux:**
```bash
source .venv/bin/activate
PYTHONPATH=api pytest -v
```

### Frontend Test Suite (`unittest.mock`)

Run from the **`frontend/`** directory with `frontend/venv` activated. All **10 unit tests** mock `dashboard.views.api_client` via `unittest.mock.patch` and run in complete isolation **without requiring the Flask API server to be online**:

**Windows (PowerShell):**
```powershell
cd frontend
.\venv\Scripts\Activate.ps1
python manage.py test -v 2
```

**macOS / Linux:**
```bash
cd frontend
source venv/bin/activate
python3 manage.py test -v 2
```

---

## 6. Repository Structure

```text
heatshield/
├── api/                                # Flask REST API (MVC Backend)
│   ├── controllers/                    # Flask Blueprints (Controller layer)
│   │   ├── __init__.py                 # Blueprint registration
│   │   ├── booking_controller.py       # /api/bookings routes
│   │   ├── centre_controller.py        # /api/centres routes
│   │   ├── health_controller.py        # /api/health route
│   │   └── request_controller.py       # /api/requests routes
│   ├── models/                         # SQLAlchemy ORM entities (Model layer)
│   │   ├── __init__.py
│   │   ├── booking.py                  # Booking table
│   │   ├── cooling_centre.py           # CoolingCentre table
│   │   └── support_request.py          # SupportRequest table
│   ├── services/                       # Shared domain validation & capacity rules
│   │   ├── __init__.py
│   │   ├── booking_service.py          # Open-centre & capacity checks
│   │   └── validation.py               # Input type validators
│   ├── views/                          # JSON response serialisers (View layer)
│   │   ├── __init__.py
│   │   └── serializers.py
│   ├── tests/                          # Automated pytest backend & security suites
│   │   ├── conftest.py
│   │   ├── test_booking_rules.py
│   │   ├── test_centres.py
│   │   ├── test_independent_security.py
│   │   └── test_requests.py
│   ├── app.py                          # Application factory & server entry point
│   ├── config.py                       # Database URI & allowed domain constants
│   ├── errors.py                       # JSON HTTP error handlers
│   ├── extensions.py                   # SQLAlchemy & Flasgger instances
│   └── seed.py                         # Initial cooling-centre seed records
├── frontend/                           # Django Staff Dashboard (Frontend)
│   ├── config/                         # Django project configuration
│   │   ├── __init__.py
│   │   ├── asgi.py
│   │   ├── settings.py                 # HEATSHIELD_API_URL & CSRF settings
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── dashboard/                      # Staff dashboard application
│   │   ├── templates/
│   │   │   └── dashboard/
│   │   │       └── index.html          # Bootstrap 5 single-page staff UI
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── api_client.py               # HTTP client wrapper for the Flask API
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── tests.py                    # 10 isolated view unit tests (unittest.mock)
│   │   ├── urls.py
│   │   └── views.py                    # Request, triage, closure & booking actions
│   ├── manage.py                       # Django CLI entry point
│   └── requirements.txt                # Frontend Python dependencies
├── requirements.txt                    # Backend & test suite Python dependencies
└── README.md                           # Project documentation
```

---

## Data Ethics & Contributors

- **Data Governance**: All resident descriptions, locations, and operational records used in this prototype are **strictly fictional**. No real personal or sensitive data should be entered.
- **Contributors**: Sahra Dordete, William Dassoler, and Ade Okuwa (COM6402 Agile Programming).

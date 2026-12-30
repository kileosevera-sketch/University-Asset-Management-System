# University Asset Management System

A full-stack application for university asset registration, departmental allocation, transfer history, straight-line depreciation, maintenance, disposal, reporting, authentication, and audit logging.

The original root [main.py](main.py) is preserved unchanged and remains independently runnable.

## Technology

- FastAPI, SQLAlchemy, Pydantic, Alembic
- MySQL; SQLite is used only for isolated tests
- JWT authentication and bcrypt password hashing
- React, Vite, React Router, Axios
- Recharts, Framer Motion, and Lucide React
- ReportLab and OpenPyXL exports

## Database Tables

`roles`, `users`, `departments`, `asset_categories`, `assets`, `asset_allocations`, `asset_transfers`, `depreciation_records`, `maintenance_records`, `disposal_records`, `audit_logs`, and `system_settings`.

## Prerequisites

- Python 3.11 or newer
- Node.js 20 or newer
- MySQL 8.x
- PowerShell

## Create the Database

```sql
CREATE DATABASE university_asset_management CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## Backend Setup

```powershell
Set-Location D:\university_assets\University_Asset_Management_System\backend
Copy-Item .env.example .env
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
```

Edit `backend/.env` and set `DB_USER`, `DB_PASSWORD`, `SECRET_KEY`, and `INITIAL_ADMIN_PASSWORD`.

Generate a JWT key:

```powershell
py -c "import secrets; print(secrets.token_urlsafe(48))"
```

Initialize and seed the database:

```powershell
py seed.py
```

The seed script is safe to rerun and does not overwrite existing user or asset records.

Start the backend:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Swagger UI: http://127.0.0.1:8000/docs

## Frontend Setup

Open a second PowerShell window:

```powershell
Set-Location D:\university_assets\University_Asset_Management_System\frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173

## Initial Administrator

- Username: `admin`
- Email: `admin@university.edu`
- Password: `INITIAL_ADMIN_PASSWORD`, default `ChangeMe@2026!`

Change the password after the first login.

## Alembic

```powershell
Set-Location D:\university_assets\University_Asset_Management_System\backend
alembic upgrade head
```

The seed script and FastAPI lifespan also create missing tables for development initialization.

## Testing

```powershell
Set-Location D:\university_assets\University_Asset_Management_System\backend
py -m pytest -q
```

```powershell
Set-Location D:\university_assets\University_Asset_Management_System\frontend
npm run build
```

## Original OOP Assignment

```powershell
Set-Location D:\university_assets\University_Asset_Management_System
py main.py
```

## Depreciation Formula

- Annual depreciation: `Purchase Value x Annual Rate`
- Years elapsed: `max(0, Reporting Year - Purchase Year)`
- Accumulated depreciation: `min(Purchase Value, Purchase Value x Annual Rate x Years Elapsed)`
- Book value: `Purchase Value - Accumulated Depreciation`

Category rates: ICT 25%, Furniture 10%, Vehicles 20%.

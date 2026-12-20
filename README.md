# GreenLeaf Grocers

A Flask and SQLite inventory, billing, and sales analytics app for a small grocery store. It includes admin/cashier roles, product management, stock deduction during billing, inventory alerts, CSV tools, a PDF receipt, charts, and pytest coverage.

## Requirements

- Python 3.10 or later
- pip

## Setup

From the project directory, create and activate a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

For Command Prompt, activate with `.venv\Scripts\activate.bat`.

## Run

Seed the local SQLite database with demo accounts, 60 products, and 520 sales:

```powershell
python seed_data.py
```

Start the application:

```powershell
python app.py
```

Open http://127.0.0.1:5000.

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Cashier | `cashier` | `cashier123` |

Change demo passwords and set a strong `SECRET_KEY` environment variable before deploying. The default configuration is for local development only. Set `DATABASE_URL` to use a different SQLAlchemy database URL. `FLASK_DEBUG=1` enables Flask debug mode for local development.

The database is created automatically at `instance/greenleaf.db` when the app starts. `seed_data.py` does not overwrite a database that already contains users.

## Features

- Admin-only product create, edit, delete, search, category filter, CSV import/export
- Cashier and admin billing with multiple line items, discounts, validation, receipt printing, and PDF download
- Transactional stock deduction and insufficient-stock prevention
- Dashboard KPIs, low-stock and near-expiry alerts
- Date-filtered daily/monthly reports, top products, category sales, and slow-moving items
- Revenue/quantity chart selector and CSV report export
- Hashed passwords and role-protected routes

## CSV format

Product import expects the columns `name`, `category`, `unit_price`, `stock_qty`, and `reorder_level`. `expiry_date` is optional and uses `YYYY-MM-DD`. A sample file is provided at `data/products.csv`.

## Tests

Run the test suite with:

```powershell
python -m pytest
```

The tests use a temporary SQLite database and cover authentication, role checks, product validation, billing totals and stock deduction, insufficient stock, and inventory alerts.

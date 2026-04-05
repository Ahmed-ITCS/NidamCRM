# NexusCRM — Django CRM Application

A full-featured Customer Relationship Management system built with Django 5, Django REST Framework, and Bootstrap 5.

---

## Features

### Authentication & Roles
| Role | Capabilities |
|------|-------------|
| **Admin** | Full access, user management, all modules |
| **Manager** | CRM, quotations, invoices (read/write), delete permissions |
| **Sales** | Create/edit customers, quotations, invoices, log interactions |
| **Customer** | View own quotations and invoices only |

### Modules
- **CRM** — Customer management, contacts, interaction history, lead tracking, tags
- **Quotations** — Line-item quotations, PDF export, email sending, version control, convert to invoice
- **Invoices** — Invoice management, partial payments, payment history, overdue tracking, PDF export
- **REST API** — JWT-authenticated API for all modules (mobile-ready)
- **Admin Panel** — Full Django admin interface

---

## Quick Start (Local SQLite)

```bash
# 1. Clone / extract the project
cd django_crm

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your settings (defaults work for local dev)

# 5. Run migrations
python manage.py migrate

# 6. Seed demo data  (optional but recommended)
python manage.py seed_data

# 7. Start the development server
python manage.py runserver
```

Open http://127.0.0.1:8000 — you'll be redirected to the login page.

### Demo Credentials
| Role | Email | Password |
|------|-------|----------|
| Admin | admin@demo.com | demo1234 |
| Manager | manager@demo.com | demo1234 |
| Sales | sales@demo.com | demo1234 |
| Customer | customer@demo.com | demo1234 |

---

## Docker Deployment

```bash
# Build and start all services (PostgreSQL + Django + Nginx)
docker-compose up --build -d

# Run migrations inside the container
docker-compose exec web python manage.py migrate

# Seed demo data
docker-compose exec web python manage.py seed_data

# Create a superuser
docker-compose exec web python manage.py createsuperuser
```

Open http://localhost (port 80 via Nginx).

---

## Project Structure

```
django_crm/
├── crm_project/          # Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── apps/
│   ├── accounts/         # Users, auth, roles, JWT
│   │   ├── models.py     # Custom User model
│   │   ├── views.py      # Login, dashboard, profile, user CRUD
│   │   ├── decorators.py # @role_required decorator
│   │   ├── serializers.py
│   │   └── management/commands/seed_data.py
│   ├── crm/              # Customers, contacts, interactions, products
│   │   ├── models.py     # Customer, Contact, Interaction, Product
│   │   ├── views.py
│   │   └── serializers.py
│   ├── quotations/       # Quotations with line items
│   │   ├── models.py     # Quotation, QuotationItem (auto-totals)
│   │   ├── views.py      # CRUD, PDF, email, versioning, convert
│   │   └── serializers.py
│   └── invoices/         # Invoices, payments
│       ├── models.py     # Invoice, InvoiceItem, Payment (auto-totals)
│       ├── views.py      # CRUD, PDF, email, payment recording
│       └── serializers.py
├── templates/            # Bootstrap 5 HTML templates
├── tests/                # 32 unit + integration tests
├── docker/               # Nginx config
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | (dev key) | Django secret key — **change in production** |
| `DEBUG` | `True` | Set to `False` in production |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated hostnames |
| `DB_ENGINE` | `django.db.backends.sqlite3` | Database backend |
| `DB_NAME` | `db.sqlite3` | Database name |
| `DB_USER` | — | DB username (PostgreSQL) |
| `DB_PASSWORD` | — | DB password (PostgreSQL) |
| `DB_HOST` | — | DB host (PostgreSQL) |
| `DB_PORT` | — | DB port (PostgreSQL) |
| `EMAIL_BACKEND` | `console` | Email backend |
| `EMAIL_HOST` | — | SMTP host |
| `EMAIL_HOST_USER` | — | SMTP username |
| `EMAIL_HOST_PASSWORD` | — | SMTP password |
| `COMPANY_NAME` | `Your Company Ltd` | Used in PDFs and emails |
| `COMPANY_ADDRESS` | — | Company address for PDFs |
| `COMPANY_EMAIL` | — | Company email for PDFs |
| `COMPANY_PHONE` | — | Company phone for PDFs |

---

## REST API

All endpoints require authentication. Obtain a JWT token:

```bash
# Get access token
curl -X POST http://localhost:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@demo.com", "password": "demo1234"}'

# Use token in subsequent requests
curl http://localhost:8000/api/v1/crm/customers/ \
  -H "Authorization: Bearer <access_token>"
```

### Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/v1/auth/token/` | Obtain JWT token pair |
| POST | `/api/v1/auth/token/refresh/` | Refresh access token |
| GET/POST | `/api/v1/crm/customers/` | List / create customers |
| GET/PUT/DELETE | `/api/v1/crm/customers/{id}/` | Customer detail |
| GET/POST | `/api/v1/crm/products/` | List / create products |
| GET/POST | `/api/v1/crm/interactions/` | List / create interactions |
| GET/POST | `/api/v1/quotations/` | List / create quotations |
| GET/PUT/DELETE | `/api/v1/quotations/{id}/` | Quotation detail |
| GET/POST | `/api/v1/invoices/` | List / create invoices |
| GET/PUT/DELETE | `/api/v1/invoices/{id}/` | Invoice detail |
| GET/POST | `/api/v1/invoices/payments/` | List / record payments |
| GET/PUT | `/api/v1/users/me/` | Current user profile |

---

## Running Tests

```bash
# Run all 32 tests
python manage.py test tests --verbosity=2

# Run a specific test module
python manage.py test tests.test_invoices
python manage.py test tests.test_api
```

---

## Production Checklist

- [ ] Set `DEBUG=False` in `.env`
- [ ] Generate a strong `SECRET_KEY` (`python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`)
- [ ] Set `ALLOWED_HOSTS` to your domain
- [ ] Switch to PostgreSQL (`DB_ENGINE=django.db.backends.postgresql`)
- [ ] Configure real SMTP email settings
- [ ] Run `python manage.py collectstatic`
- [ ] Use HTTPS in production (add SSL cert to Nginx)
- [ ] Set `CORS_ALLOWED_ORIGINS` to your frontend domain

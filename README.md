# EventHub Backend Service

Django REST Framework API for event and conference management, using email-based
accounts and token authentication. The repository includes a responsive browser UI,
DRF endpoints, a complete Postman suite, and a visual PDF report.

## Project structure

```text
DTI412-Midterm-Lab/
├── backend/
│   ├── apps/events/       Django event application
│   ├── config/            Django settings and root URLs
│   ├── static/            Shared UI assets
│   ├── manage.py
│   └── requirements.txt
├── docs/
│   └── 240702402649_midterm_practical.pdf
├── postman/
│   └── EventHub_API_Tests.postman_collection.json
└── README.md
```

## Setup

From `backend`:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a MySQL database named `EventHub`:

```sql
CREATE DATABASE EventHub CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Set the connection settings in the same PowerShell session before running
Django commands. Do not commit credentials:

```powershell
$env:MYSQL_DATABASE = "EventHub"
$env:MYSQL_USER = "root"
$env:MYSQL_PASSWORD = "your-mysql-password"
$env:MYSQL_HOST = "127.0.0.1"
$env:MYSQL_PORT = "3306"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The project uses MySQL by default. `MYSQL_USER` and `MYSQL_PASSWORD` should
match an account that can create and modify tables in the `EventHub` database.
Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, and `DJANGO_ALLOWED_HOSTS` in
deployment environments.

## API

- `GET /auth/register/` — open the registration form; submit it to create an account.
- `POST /api/auth/register/` — register with `email` and `password`.
- `POST /api/auth/token/` — exchange email/password for a DRF token.
- `GET /api/categories/` — list event categories.
- `/api/events/` — list, create, retrieve, update, and delete events.
- `POST|DELETE /api/events/{id}/registration/` — register/unregister the authenticated user.

Event listing supports `category` (slug), `price_min`, `price_max`, `deal=true`,
`search`, `ordering`, and page-number pagination. Event reads include category,
organizer, attendee details, and attendee count. Creating, updating, and deleting
events requires authentication; only the event organizer or a staff user may
modify an existing event.

Import `postman/EventHub_API_Tests.postman_collection.json`
into Postman, start the server, and run the collection in order. Change
`categoryId` if you use a category with a different database ID.

## Tests

```powershell
python manage.py test events
```
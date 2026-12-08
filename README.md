# ArriveSafe

**ArriveSafe** is a web-based personal safety application developed with Django. It allows users to plan trips, share their journey with trusted contacts, and check in safely upon arrival.

The purpose of the application is to provide an additional layer of reassurance when travelling alone or going to unfamiliar places.

> **Disclaimer:** ArriveSafe is not a replacement for emergency services. In case of an emergency, contact the appropriate emergency services immediately.

## Live Demo

https://arrivesafe.onrender.com

## Features

- **User accounts:** Registration, login, logout, and profile management.
- **User profiles:** Manage personal information, profile pictures, and safety preferences.
- **Trusted contacts:** Add and manage people who can be notified about a trip.
- **Safe locations:** Create and manage saved locations, with optional photos.
- **Public places:** Users can share a place publicly; a moderator verifies it before it appears on the public page.
- **Trip management:** Create, view, update, and manage trips, with search, status filtering and sorting.
- **Trip check-ins:** Record check-ins and mark a trip as arrived.
- **Trip status rules:** A trip moves through fixed states (planned, active, reminded, escalated, arrived, cancelled, resolved). Invalid changes are rejected with a custom `InvalidTripStateError`.
- **Trip sharing:** Share trip status through a private link that needs no account.
- **Safety alerts:** Reminders and escalation emails when a trip becomes overdue.
- **Background tasks:** Celery tasks for the overdue-trip scan and alert emails.
- **REST API:** API endpoints built with Django REST Framework.
- **Access control:** Authentication, groups with different permissions, and ownership restrictions.
- **Responsive interface:** Reusable templates, partials, custom error pages and static styling.

## Technologies Used

- Python
- Django
- PostgreSQL
- Django REST Framework
- Celery
- Redis (optional task broker)
- HTML
- CSS
- JavaScript
- Gunicorn
- WhiteNoise
- Git and GitHub
- Render

## Project Structure

The project is organized into separate Django applications:

| Application | Responsibility |
|---|---|
| `accounts` | Custom user model, profiles, registration and login |
| `contacts` | Trusted contacts |
| `places` | Saved safe locations, public places and moderation |
| `trips` | Trip planning, status changes, check-ins and the share page |
| `alerts` | Safety alerts sent to contacts |
| `api` | REST API endpoints |
| `core` | Shared base models, mixins, template filters and the home page |
| `config` | Project configuration and settings |

## Roles and Permissions

- **Users** group: assigned automatically on registration. Users have full CRUD on their own contacts, places and trips and can only see their own data.
- **Moderators** group: can verify public places. Moderators cannot see other users' private trips or contacts. To create a moderator, add a user to the Moderators group in `/admin/`.

Both groups, and their permissions, are created automatically when you run `python manage.py migrate`.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/mihaelabozeva/arriveSafe.git
cd arriveSafe
```

### 2. Create and activate a virtual environment

On macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create the PostgreSQL database

Create an empty PostgreSQL database, for example:

```bash
createdb arrivesafe
```

### 5. Configure environment variables

Create a `.env` file in the project root.

Use `.env.example` as a starting point:

```bash
cp .env.example .env
```

Generate a secure Django secret key and replace the example value:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Example environment configuration:

```env
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Optional Redis configuration
# REDIS_URL=

# Optional website URL
# SITE_URL=http://127.0.0.1:8000

# PostgreSQL is required.
# Fill in your database connection details.
DB_NAME=arrivesafe
DB_USER=your-database-user
DB_PASS=your-database-password
DB_HOST=localhost
DB_PORT=5432
```

**Important:** Never commit your actual `.env` file or expose your secret key or database credentials.

### 6. Apply database migrations

```bash
python manage.py migrate
```

### 7. Create an administrator account

```bash
python manage.py createsuperuser
```

Follow the instructions in the terminal.

### 8. Start the development server

```bash
python manage.py runserver
```

Open the application at:

http://127.0.0.1:8000/

## Database

ArriveSafe uses PostgreSQL.

The database configuration is managed through environment variables.

Locally, configure:

- `DB_NAME`
- `DB_USER`
- `DB_PASS`
- `DB_HOST`
- `DB_PORT`

For Render deployment, the application uses the `DATABASE_URL` environment variable.

## Background Tasks

The project uses Celery for background processing of safety-related tasks:

- `scan_overdue_trips` runs every minute (Celery beat). An active trip past its expected arrival becomes *reminded* and the traveller gets an email. A reminded trip past its grace period becomes *escalated* and each contact gets an alert email with the share link. The task is idempotent, so running it twice never duplicates alerts.
- `send_alert` and `send_reminder` send the emails. `send_alert` retries with growing delays if sending fails.

Redis can be configured as the Celery message broker using:

```env
REDIS_URL=your-redis-connection-url
```

With Redis, start a worker and the scheduler in two terminals:

```bash
celery -A config worker -l info
celery -A config beat -l info
```

When Redis is not configured, the project uses Celery's eager execution mode, so tasks run immediately in the same process. In that mode there is no scheduler, so check for overdue trips manually with:

```bash
python manage.py scan_overdue
```

## REST API

The application provides a REST API built with Django REST Framework. All routes are under:

```text
/api/
```

| Endpoint | Access |
|---|---|
| `GET /api/share/<token>/` | Public, throttled, returns minimal trip status data |
| `/api/trips/` | Logged-in owner only: list, create, retrieve, update, delete |
| `POST /api/trips/<id>/start/` | Owner only: start a trip |
| `POST /api/trips/<id>/arrive/` | Owner only: mark a trip as arrived |
| `POST /api/trips/<id>/cancel/` | Owner only: cancel a trip |
| `GET /api/locations/` | Public, verified public places only |

The API is configured with authentication, an `IsOwner` permission, pagination and throttling. A forbidden state change returns `400` with the reason.

## Testing

The project includes automated tests for its Django applications (models, forms, views, permissions, the API and the Celery tasks).

Run the complete test suite using:

```bash
python manage.py test
```

Check the project configuration:

```bash
python manage.py check
```

Check whether model changes require new migrations:

```bash
python manage.py makemigrations --check --dry-run
```

## Static and Media Files

Static files are collected for deployment using:

```bash
python manage.py collectstatic --no-input
```

WhiteNoise is configured to serve static files in the deployed application.

User-uploaded media files, such as profile pictures and place photos, are stored in the `media/` folder. On hosting with a temporary disk (such as the free Render plan) uploaded files are lost when the server restarts or is redeployed. Production use needs persistent storage, for example a cloud storage service.

## Deployment

ArriveSafe is deployed using **Render**.

The deployment configuration is defined in:

- `render.yaml`: Render Blueprint configuration.
- `build.sh`: Build and deployment commands.

The deployment process installs dependencies, collects static files, applies database migrations, and starts the Django application using Gunicorn.

Environment variables used in production:

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django secret key (generated by Render) |
| `DEBUG` | Set to `False` in production |
| `DATABASE_URL` | PostgreSQL connection string (from the Render database) |
| `SITE_URL` | Public address of the site, used in alert emails |
| `REDIS_URL` | Optional, enables a real Celery worker and scheduler |

Production environment variables must be configured securely through the hosting provider.

## Security

The project includes:

- Environment-based secret configuration.
- Password-protected user accounts.
- Authentication and authorization checks.
- Ownership restrictions for user-specific data (other users' objects return 404).
- Group-based permissions for moderation.
- API permissions and throttling on the public share endpoint.
- CSRF protection provided by Django.
- Production HTTPS configuration (secure cookies, SSL redirect and HSTS).

## Known Limitations

- On the free Render plan there is no Celery worker or scheduler, so overdue trips are not checked automatically. Use `python manage.py scan_overdue`, or run a worker and beat with Redis.
- Emails are printed to the server log (console email backend) and are not sent to real addresses.
- Uploaded files are stored on the server disk, which the free plan resets on each deploy.
- Each trip uses a single share link without expiry.

## Author

**Mihaela Bozeva**

GitHub: https://github.com/mihaelabozeva

## Project

ArriveSafe was developed as a Django web application project for the SoftUni Django Advanced course.

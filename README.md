# ArriveSafe

**ArriveSafe** is a web-based personal safety application developed with Django. It allows users to plan trips, share their journey with trusted contacts, and check in safely upon arrival.

The purpose of the application is to provide an additional layer of reassurance when travelling alone or going to unfamiliar places.

> **Disclaimer:** ArriveSafe is not a replacement for emergency services. In case of an emergency, contact the appropriate emergency services immediately.

## Features

- **User accounts:** Registration, login, logout, and profile management.
- **User profiles:** Manage personal information, profile pictures, and safety preferences.
- **Trusted contacts:** Add and manage people who can be notified about a trip.
- **Safe locations:** Create and manage saved locations.
- **Trip management:** Create, view, update, and manage trips.
- **Trip check-ins:** Record safe arrival and update trip status.
- **Trip sharing:** Share trip information through a private link.
- **Safety alerts:** Handle reminders and escalation when a trip becomes overdue.
- **Background tasks:** Celery integration for scheduled safety-related tasks.
- **REST API:** API endpoints built with Django REST Framework.
- **Access control:** Authentication, permissions, and ownership restrictions.
- **Responsive interface:** Reusable templates and static styling.

## Technologies Used

- Python
- Django
- PostgreSQL
- SQLite (local development option)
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
| `accounts` | User accounts and profiles |
| `contacts` | Trusted contacts |
| `places` | Saved safe locations |
| `trips` | Trip planning and check-ins |
| `alerts` | Safety reminders and alerts |
| `api` | REST API endpoints |
| `core` | Shared functionality and main pages |
| `config` | Project configuration and settings |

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

### 4. Configure environment variables

Create a `.env` file in the project root.

Use `.env.example` as a starting point:

```bash
cp .env.example .env
```

Generate a secure Django secret key and replace the example value.

Example environment configuration:

```env
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Optional Redis configuration
# REDIS_URL=

# Optional website URL
# SITE_URL=http://127.0.0.1:8000

# Leave DB_NAME empty to use SQLite.
# Configure these values to use PostgreSQL.
DB_NAME=
DB_USER=
DB_PASS=
DB_HOST=localhost
DB_PORT=5432
```

**Important:** Never commit your actual `.env` file or expose your secret key or database credentials.

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Create an administrator account

```bash
python manage.py createsuperuser
```

Follow the instructions in the terminal.

### 7. Start the development server

```bash
python manage.py runserver
```

Open the application at:

http://127.0.0.1:8000/

## Database

ArriveSafe supports SQLite for local development and PostgreSQL for deployment.

The database configuration is managed through environment variables.

To use PostgreSQL locally, configure:

- `DB_NAME`
- `DB_USER`
- `DB_PASS`
- `DB_HOST`
- `DB_PORT`

For Render deployment, the application uses the `DATABASE_URL` environment variable.

## Background Tasks

The project integrates Celery for background processing of safety-related tasks.

Redis can be configured as the Celery message broker using:

```env
REDIS_URL=your-redis-connection-url
```

When Redis is not configured, the project uses Celery's eager execution mode, allowing tasks to execute synchronously.

A continuously running Celery worker and scheduler are required for automatic background processing in a production environment.

## REST API

The application provides REST API functionality using Django REST Framework.

API routes are available under:

```text
/api/
```

API access is configured with authentication, permissions, pagination, and throttling.

## Testing

The project includes automated tests for its Django applications.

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

User-uploaded media files, such as profile pictures, require suitable persistent storage in production.

## Deployment

ArriveSafe is deployed using **Render**.

The deployment configuration is defined in:

- `render.yaml` — Render Blueprint configuration.
- `build.sh` — Build and deployment commands.

The deployment process installs dependencies, collects static files, applies database migrations, and starts the Django application using Gunicorn.

Production environment variables must be configured securely through the hosting provider.

## Security

The project includes:

- Environment-based secret configuration.
- Password-protected user accounts.
- Authentication and authorization checks.
- Ownership restrictions for user-specific data.
- API permissions and throttling.
- CSRF protection provided by Django.
- Production HTTPS configuration.

## Author

**Mihaela Bozeva**

GitHub: https://github.com/mihaelabozeva

## Project

ArriveSafe was developed as a Django web application project for the SoftUni Django Advanced course.

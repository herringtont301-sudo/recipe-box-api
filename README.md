# Recipe Box API

Developed by Tanya Herrington as part of the Maestro
College AI Software Engineering program.

## Project Overview

A Flask REST API demonstrating secure backend development,
layered application architecture, relational database
management, authentication, authorization, and automated
acceptance testing.

## Technologies

- Python 3.14
- Flask
- Flask-SQLAlchemy
- SQLAlchemy ORM
- SQLite
- PyJWT
- Werkzeug password hashing
- Python-dotenv
- Git and GitHub

## Application Architecture

The application uses a modular architecture with
separation of responsibilities.

- app/__init__.py - Application factory
- app/config.py - Environment-specific configuration
- app/extensions.py - SQLAlchemy initialization
- app/models.py - Database models
- app/auth_routes.py - Authentication endpoints
- app/auth_service.py - Authentication business logic
- app/recipe_routes.py - Recipe endpoints
- app/recipe_service.py - Recipe business logic
- app/middleware.py - Authentication and authorization
- wsgi.py - Application entry point
- run_acceptance_tests.py - Automated acceptance tests

## Security Features

- Hashed password storage
- Signed JWT authentication
- Token expiration validation
- Role-based authorization
- Recipe ownership enforcement for updates and deletes
- Administrator authorization
- Server-controlled ownership and user roles
- Environment-based secret management
- Database transaction rollback on integrity errors

## Installation

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Environment Configuration

Create a local .env file with independently generated
secret values for each environment.

```text
JWT_SECRET=your_development_secret
TEST_JWT_SECRET=your_testing_secret
PROD_JWT_SECRET=your_production_secret
```

Generate a secure random secret locally:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Never commit actual secrets, tokens, passwords, or
database files to GitHub.

## Run the Application

```powershell
python -m flask --app wsgi run --port 5001
```

Local development URL:

http://127.0.0.1:5001

The application factory initializes missing database
tables through SQLAlchemy.

The default development database is instance/recipes.db.

## API Endpoints

| Method | Endpoint | Success | Access |
|---|---|---|---|
| GET | / | 200 | Public |
| POST | /users | 201 | Public |
| POST | /login | 200 | Public |
| GET | /recipes | 200 | Public |
| GET | /recipes/count | 200 | Public |
| GET | /recipes/{id} | 200 | Public |
| POST | /recipes | 201 | Authenticated |
| PATCH | /recipes/{id} | 200 | Owner or admin |
| DELETE | /recipes/{id} | 204 | Owner or admin |

## HTTP Status Codes

| Code | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 204 | Successful deletion |
| 400 | Invalid request |
| 401 | Authentication required or invalid |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 409 | Database constraint conflict |

## Database Management

Application database operations use SQLAlchemy ORM.

Database writes are committed through db.session.
Integrity errors trigger transaction rollback.

Development, testing, and production configurations
support separate databases and JWT secrets.

## Automated Acceptance Testing

Run:

```powershell
python run_acceptance_tests.py
```

The acceptance testing suite uses an isolated temporary
SQLite database rather than the development database.

Latest verified result: December 11, 2026

- Planned: 21
- Executed: 21
- Passed: 21
- Failed: 0
- Pending: 0

Verification commit: 4701722

## Known Limitations

- Private recipe visibility is not yet enforced on
  recipe retrieval endpoints.
- Production deployment has not been validated.
- Database schema migration tooling is not yet implemented.

## Development Practices

- Incremental development
- Version control
- Defect identification and correction
- Regression testing
- Database integrity verification
- Security validation
- Evidence-based documentation

## Author

Tanya Herrington

AI Software Engineering
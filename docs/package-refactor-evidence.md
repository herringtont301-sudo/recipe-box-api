
# Recipe Box API — Package Refactoring and Security Evidence

**Engineer:** Tanya Michelle Herrington
**Date:** December 10, 2026
**Course:** BE105 — Advanced Backend Concepts and Microservices
**Project:** Recipe Box API

## 1. Objective

Refactor the application into a maintainable Python package
with separated responsibilities while preserving existing
API functionality and security controls.

## 2. Application Architecture

Request → Route → Service → Data Layer → SQLite

Security middleware protects restricted endpoints before
business logic is executed.

| File | Responsibility |
|---|---|
| wsgi.py | Application entry point |
| app/__init__.py | Application factory |
| app/config.py | Environment configuration |
| app/auth_routes.py | Authentication HTTP endpoints |
| app/auth_service.py | Authentication business logic |
| app/recipe_routes.py | Recipe HTTP endpoints |
| app/recipe_service.py | Recipe business logic |
| app/middleware.py | Authentication and authorization |
| app/db.py | Database operations |
| app/utils.py | Shared utility functions |

The legacy app/app.py module was removed.

## 3. New Endpoint

GET /recipes/count

Returns the number of public recipes.

Verified behavior:
- Initial public recipe count: 2
- Creating a private recipe: count remained 2
- Creating a public recipe: count increased to 3

This endpoint follows the route, service and data
architecture without placing SQL inside the route.

## 4. Manual HTTP Regression Testing

Testing environment: http://127.0.0.1:5002
Database: test_recipes.db

Tools used:
- Windows PowerShell
- Invoke-WebRequest
- curl.exe
- SQLite CLI
- Python
- Flask
- Git

| Test | Expected | Actual | Result |
|---|---|---|---|
| API home | 200 | 200 | PASS |
| List recipes | 200 | 200 | PASS |
| Retrieve recipe | 200 | 200 | PASS |
| Retrieve nonexistent recipe | 404 | 404 | PASS |
| Register user | 201 | 201 | PASS |
| Duplicate registration | 409 | 409 | PASS |
| Unauthorized role assignment | 400 | 400 | PASS |
| Successful login | 200 | 200 | PASS |
| Incorrect password | 401 | 401 | PASS |
| Missing JWT | 401 | 401 | PASS |
| Invalid JWT | 401 | 401 | PASS |
| Expired JWT | 401 | 401 | PASS |
| Create recipe | 201 | 201 | PASS |
| Duplicate recipe | 409 | 409 | PASS |
| Unauthorized ownership creation | 400 | 400 | PASS |
| Unauthorized ownership update | 400 | 400 | PASS |
| Owner PATCH | 200 | 200 | PASS |
| Non-owner PATCH | 403 | 403 | PASS |
| Administrator PATCH | 200 | 200 | PASS |
| Owner DELETE | 204 | 204 | PASS |
| Non-owner DELETE | 403 | 403 | PASS |
| Administrator DELETE | 204 | 204 | PASS |
| PATCH nonexistent recipe | 404 | 404 | PASS |
| DELETE nonexistent recipe | 404 | 404 | PASS |
| Revoked administrator privileges | 403 | 403 | PASS |

Total documented HTTP regression checks: 25
Passed: 25
Failed: 0

## 5. Role-Based Access Control

| Caller | PATCH | DELETE |
|---|---|---|
| Recipe owner | 200 | 204 |
| Non-owner | 403 | 403 |
| Administrator | 200 | 204 |

Administrator updates preserved the original recipe owner.

Administrator deletion was verified directly in SQLite.

Temporary administrator privileges were removed after testing.

A previously issued administrator JWT was subsequently
rejected with 403 when attempting an operation requiring
elevated privileges.

This confirms that authorization uses the current database
role rather than relying solely on the role stored in a JWT.

## 6. JWT Expiration Evidence

HTTP response: 401 Unauthorized

Response body:

{"error":"token expired, please log in again"}

An intentionally expired token was generated using the
testing configuration without exposing the signing secret.

## 7. Database Integrity Evidence

The following behaviors were verified directly in SQLite:

- Recipe ownership assigned by the server.
- Authorized updates persisted.
- Unauthorized updates did not change the recipe.
- Unauthorized deletion did not remove the recipe.
- Authorized deletion removed the recipe.
- Administrator updates preserved ownership.
- Unauthorized ownership reassignment was rejected.
- Duplicate recipe titles did not create duplicate records.

Duplicate title verification:

Expected matching records: 1
Actual matching records: 1

Result: PASS

## 8. Environment Isolation

| Database check | Expected | Actual | Result |
|---|---|---|---|
| Development recipes | 10 | 10 | PASS |
| Regression users in development | 0 | 0 | PASS |
| Final testing recipes | 4 | 4 | PASS |
| Final testing users | 3 | 3 | PASS |
| Final testing administrators | 0 | 0 | PASS |

Development recipe counts remained unchanged during
testing, and the regression user was not present in the
development database.

All disposable regression recipes were removed.

These checks verify the recorded counts and selected
records, not every value in either database.

## 9. Security Controls Demonstrated

- Password hashing
- Environment-based JWT secrets
- Signed JWT authentication
- JWT expiration enforcement
- Centralized security middleware
- Role-based access control
- Resource ownership enforcement
- Server-controlled ownership assignment
- Unauthorized role assignment rejection
- Parameterized SQL values
- Database uniqueness enforcement
- Environment-specific database configuration
- Administrator privilege revocation

## 10. Known Limitations and Future Improvements

The following limitations remain documented:

- Existing GET endpoints expose private recipes.
- Unknown configuration names default to development.
- WSGI explicitly selects the development configuration.
- Automated regression testing is not yet implemented.
- Input validation requires further strengthening.
- Recipe ownership lacks a database foreign key constraint.
- SQLite may reuse deleted recipe IDs under the current schema.

These limitations were not changed during this refactor.

The unrelated root init_db.py modification is excluded
from this refactoring commit.

This report does not certify production readiness or
represent a comprehensive penetration test.

## 11. Engineering Outcome

The Recipe Box API was successfully reorganized into
a layered application package.

All 25 documented manual HTTP regression checks returned
their expected status codes.

Database integrity, ownership enforcement, administrator
authorization and selected environment isolation checks
were independently verified using SQLite.

The project demonstrates practical experience in backend
architecture, API security, regression testing, database
verification and transparent engineering documentation.

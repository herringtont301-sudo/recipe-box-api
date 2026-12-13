# Recipe Box API — Refactor Plan

## Current Architecture Baseline

- Original application: app.py
- Distinct responsibilities: 18
- Architecture: Single-file Flask application

<!-- acceptance-tests:start -->
## Acceptance list (public contract)

Total planned tests: 21
Executed tests: 21
Passed: 21
Failed: 0
Pending: 0

Tests use a disposable SQLite database.
Tokens and test passwords are redacted.

### 1. Successful registration

- **Name:** Successful registration
- **Method & URL:** POST /users
- **Auth / Headers:** None; Content-Type: application/json
- **Request body:**
```json
{
  "username": "acceptance_a",
  "email": "a@example.test",
  "password": "<test password>"
}
```
- **Expected status:** 201
- **Actual status:** 201
- **Actual response body:**
```json
{
  "email": "a@example.test",
  "id": 1,
  "role": "user",
  "username": "acceptance_a"
}
```
- **Notes:** Server assigns ID and user role. No password or hash returned.
- **Test result:** PASS

### 2. Duplicate registration

- **Name:** Duplicate registration
- **Method & URL:** POST /users
- **Auth / Headers:** None; Content-Type: application/json
- **Request body:**
```json
{
  "username": "acceptance_a",
  "email": "a@example.test",
  "password": "<test password>"
}
```
- **Expected status:** 409
- **Actual status:** 409
- **Actual response body:**
```json
{
  "error": "a user with that username or email already exists"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 3. Successful login

- **Name:** Successful login
- **Method & URL:** POST /login
- **Auth / Headers:** None; Content-Type: application/json
- **Request body:**
```json
{
  "username": "acceptance_a",
  "password": "<test password>"
}
```
- **Expected status:** 200
- **Actual status:** 200
- **Actual response body:**
```json
{
  "token": "<redacted>"
}
```
- **Notes:** Returns a JWT. Token redacted in report.
- **Test result:** PASS

### 4. Failed login

- **Name:** Failed login
- **Method & URL:** POST /login
- **Auth / Headers:** None; Content-Type: application/json
- **Request body:**
```json
{
  "username": "acceptance_a",
  "password": "<test password>"
}
```
- **Expected status:** 401
- **Actual status:** 401
- **Actual response body:**
```json
{
  "error": "invalid username or password"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 5. Successful recipe creation

- **Name:** Successful recipe creation
- **Method & URL:** POST /recipes
- **Auth / Headers:** Bearer USER_A_TOKEN; Content-Type: application/json
- **Request body:**
```json
{
  "title": "Test Soup",
  "ingredients": "Water, salt",
  "instructions": "Mix",
  "is_public": true
}
```
- **Expected status:** 201
- **Actual status:** 201
- **Actual response body:**
```json
{
  "id": 1,
  "ingredients": "Water, salt",
  "instructions": "Mix",
  "is_public": true,
  "prep_time_minutes": null,
  "title": "Test Soup"
}
```
- **Notes:** Ownership verified in the isolated database.
- **Test result:** PASS

### 6. List recipes as owner

- **Name:** List recipes as owner
- **Method & URL:** GET /recipes
- **Auth / Headers:** Bearer USER_A_TOKEN
- **Request body:**
```json
null
```
- **Expected status:** 200
- **Actual status:** 200
- **Actual response body:**
```json
[
  {
    "id": 1,
    "ingredients": "Water, salt",
    "instructions": "Mix",
    "is_public": true,
    "prep_time_minutes": null,
    "title": "Test Soup"
  }
]
```
- **Notes:** Current list endpoint returns all recipes.
- **Test result:** PASS

### 7. List recipes as user with no owned recipes

- **Name:** List recipes as user with no owned recipes
- **Method & URL:** GET /recipes
- **Auth / Headers:** Bearer USER_B_TOKEN
- **Request body:**
```json
null
```
- **Expected status:** 200
- **Actual status:** 200
- **Actual response body:**
```json
[
  {
    "id": 1,
    "ingredients": "Water, salt",
    "instructions": "Mix",
    "is_public": true,
    "prep_time_minutes": null,
    "title": "Test Soup"
  }
]
```
- **Notes:** Current API does not filter the list by ownership.
- **Test result:** PASS

### 8. Missing recipe ingredients

- **Name:** Missing recipe ingredients
- **Method & URL:** POST /recipes
- **Auth / Headers:** Bearer USER_A_TOKEN; Content-Type: application/json
- **Request body:**
```json
{
  "title": "Incomplete Recipe"
}
```
- **Expected status:** 400
- **Actual status:** 400
- **Actual response body:**
```json
{
  "error": "title and ingredients are required"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 9. Owner updates recipe

- **Name:** Owner updates recipe
- **Method & URL:** PATCH /recipes/1
- **Auth / Headers:** Bearer USER_A_TOKEN; Content-Type: application/json
- **Request body:**
```json
{
  "title": "Updated Soup"
}
```
- **Expected status:** 200
- **Actual status:** 200
- **Actual response body:**
```json
{
  "id": 1,
  "ingredients": "Water, salt",
  "instructions": "Mix",
  "is_public": true,
  "prep_time_minutes": null,
  "title": "Updated Soup"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 10. Non-owner update forbidden

- **Name:** Non-owner update forbidden
- **Method & URL:** PATCH /recipes/1
- **Auth / Headers:** Bearer USER_B_TOKEN; Content-Type: application/json
- **Request body:**
```json
{
  "title": "Unauthorized Update"
}
```
- **Expected status:** 403
- **Actual status:** 403
- **Actual response body:**
```json
{
  "error": "forbidden: you do not own this recipe"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 11. Non-owner delete forbidden

- **Name:** Non-owner delete forbidden
- **Method & URL:** DELETE /recipes/1
- **Auth / Headers:** Bearer USER_B_TOKEN
- **Request body:**
```json
null
```
- **Expected status:** 403
- **Actual status:** 403
- **Actual response body:**
```json
{
  "error": "forbidden: you do not own this recipe"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 12. Missing authentication token

- **Name:** Missing authentication token
- **Method & URL:** POST /recipes
- **Auth / Headers:** None; Content-Type: application/json
- **Request body:**
```json
{
  "title": "Test Soup",
  "ingredients": "Water, salt",
  "instructions": "Mix",
  "is_public": true
}
```
- **Expected status:** 401
- **Actual status:** 401
- **Actual response body:**
```json
{
  "error": "missing or invalid Authorization header"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 13. Invalid authentication token

- **Name:** Invalid authentication token
- **Method & URL:** POST /recipes
- **Auth / Headers:** Bearer INVALID_TOKEN; Content-Type: application/json
- **Request body:**
```json
{
  "title": "Test Soup",
  "ingredients": "Water, salt",
  "instructions": "Mix",
  "is_public": true
}
```
- **Expected status:** 401
- **Actual status:** 401
- **Actual response body:**
```json
{
  "error": "invalid token"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 14. Client-supplied admin role rejected

- **Name:** Client-supplied admin role rejected
- **Method & URL:** POST /users
- **Auth / Headers:** None; Content-Type: application/json
- **Request body:**
```json
{
  "username": "bad_role",
  "email": "bad@example.test",
  "password": "<test password>",
  "role": "admin"
}
```
- **Expected status:** 400
- **Actual status:** 400
- **Actual response body:**
```json
{
  "error": "role is assigned by the server"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 15. Client-supplied owner ID rejected

- **Name:** Client-supplied owner ID rejected
- **Method & URL:** POST /recipes
- **Auth / Headers:** Bearer USER_A_TOKEN; Content-Type: application/json
- **Request body:**
```json
{
  "title": "Test Soup",
  "ingredients": "Water, salt",
  "instructions": "Mix",
  "is_public": true,
  "user_id": 2
}
```
- **Expected status:** 400
- **Actual status:** 400
- **Actual response body:**
```json
{
  "error": "user_id is assigned by the server"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 16. Recipe ownership change rejected

- **Name:** Recipe ownership change rejected
- **Method & URL:** PATCH /recipes/1
- **Auth / Headers:** Bearer USER_A_TOKEN; Content-Type: application/json
- **Request body:**
```json
{
  "user_id": 2
}
```
- **Expected status:** 400
- **Actual status:** 400
- **Actual response body:**
```json
{
  "error": "user_id cannot be changed"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 17. Owner deletes recipe

- **Name:** Owner deletes recipe
- **Method & URL:** DELETE /recipes/1
- **Auth / Headers:** Bearer USER_A_TOKEN
- **Request body:**
```json
null
```
- **Expected status:** 204
- **Actual status:** 204
- **Actual response body:**
```json
null
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 18. Retrieve nonexistent recipe

- **Name:** Retrieve nonexistent recipe
- **Method & URL:** GET /recipes/1
- **Auth / Headers:** None
- **Request body:**
```json
null
```
- **Expected status:** 404
- **Actual status:** 404
- **Actual response body:**
```json
{
  "error": "recipe not found"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 19. Update nonexistent recipe

- **Name:** Update nonexistent recipe
- **Method & URL:** PATCH /recipes/1
- **Auth / Headers:** Bearer USER_A_TOKEN; Content-Type: application/json
- **Request body:**
```json
{
  "title": "Missing"
}
```
- **Expected status:** 404
- **Actual status:** 404
- **Actual response body:**
```json
{
  "error": "recipe not found"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 20. Delete nonexistent recipe

- **Name:** Delete nonexistent recipe
- **Method & URL:** DELETE /recipes/1
- **Auth / Headers:** Bearer USER_A_TOKEN
- **Request body:**
```json
null
```
- **Expected status:** 404
- **Actual status:** 404
- **Actual response body:**
```json
{
  "error": "recipe not found"
}
```
- **Notes:** Standard contract check.
- **Test result:** PASS

### 21. Administrator deletes another user's recipe

- **Name:** Administrator deletes another user's recipe
- **Method & URL:** DELETE /recipes/1
- **Auth / Headers:** Bearer ADMIN_TOKEN
- **Request body:**
```json
null
```
- **Expected status:** 204
- **Actual status:** 204
- **Actual response body:**
```json
null
```
- **Notes:** Admin privileges assigned only in disposable database.
- **Test result:** PASS

<!-- acceptance-tests:end -->
## Phase 1 — Package Structure and WSGI Entry Point

Date: December 7, 2026

- Original app.py responsibilities: 18
- Original acceptance test baseline: 21/21 passing
- Created app/ Python package
- Created app/__init__.py
- Lines in app/__init__.py: 1
- Moved application definition into app/app.py
- Separated application definition from server startup
- Created wsgi.py entry point
- WSGI server startup: PASS
- User registration: 201 PASS
- User login: 200 PASS
- JWT extraction: PASS
- Recipe retrieval: 200 PASS
- Full post-refactor acceptance testing: Pending
# Recipe Box API — End-to-End Security Audit

**Date:** December 4, 2026  
**Course:** BE104 — Unit 04, Lesson 4  
**Application:** Recipe Box API  
**Framework:** Python, Flask, SQLite  
**Authentication:** Signed JWT (HS256)  
**Environment:** Local development  

## 1. Executive Summary

The purpose of this security audit was to evaluate the authentication, authorization, password storage, ownership enforcement, and role-based access controls implemented in the Recipe Box API.

Testing was conducted using PowerShell, curl, and direct read-only SQLite queries.

## 2. Safe Password Storage

Security controls:

- Passwords are hashed before database insertion.
- The users table contains a password_hash column.
- Login verifies the submitted password against the stored hash.
- Password hashes are not returned in API responses.

**Implementation status:** Implemented.

**Audit result:** Database inspection evidence pending documentation.

## 3. Authentication Testing

Protected endpoint: POST /recipes

| Test | Expected | Actual | Result |
|---|---|---|---|
| Missing Authorization header | 401 | 401 | PASS |
| Invalid JWT | 401 | 401 | PASS |
| Valid JWT | 201 | 201 | PASS |
| Server-assigned ownership | Owner ID 1 | Owner ID 1 | PASS |

Anonymous response:

```json
{
  "error": "missing or invalid Authorization header"
}
```

Invalid-token response:

```json
{
  "error": "invalid token"
}
```

A valid token successfully created recipe ID 7. SQLite confirmed that the recipe was assigned to user ID 1.

## 4. Cross-User Ownership Protection

Test accounts:

- tanya1: Recipe owner, user ID 1.
- rbac_owner: Authenticated non-owner, user ID 6.

Test resource: Recipe ID 7.

| Request | Expected | Actual | Result |
|---|---|---|---|
| GET /recipes/7 | 200 | 200 | PASS |
| Non-owner PATCH /recipes/7 | 403 | 403 | PASS |
| Non-owner DELETE /recipes/7 | 403 | 403 | PASS |
| Database integrity | Unchanged | Unchanged | PASS |
| Owner PATCH | 200 | Pending evidence | Pending |
| Owner DELETE | 204 | Pending evidence | Pending |

Unauthorized response:

```json
{
  "error": "forbidden: you do not own this recipe"
}
```

Following both unauthorized requests, SQLite confirmed that recipe ID 7 retained its original title, Audit Valid Token Test, and owner ID 1.

## 5. Administrator Authorization

The application implements role-based access control using centralized authorization middleware.

Ordinary users cannot modify or delete recipes belonging to other users. Administrators are permitted to override recipe ownership restrictions.

| Test | Expected | Prior verified result |
|---|---|---|
| Normal non-owner PATCH | 403 | PASS |
| Normal non-owner DELETE | 403 | PASS |
| Administrator PATCH | 200 | PASS |
| Administrator DELETE | 204 | PASS |

These administrator permissions were verified during previous development testing. Fresh administrator regression evidence is pending documentation.

The application does not currently provide a dedicated administrator-only endpoint.

## 6. Regression Testing

Previously vulnerable operations were retested.

### Anonymous recipe creation

- Method: POST
- Endpoint: /recipes
- Authorization: None
- Actual status: 401 Unauthorized
- Result: PASS — Exploit blocked.

### Cross-user recipe modification

- Method: PATCH
- Endpoint: /recipes/7
- Authenticated user: rbac_owner
- Actual status: 403 Forbidden
- Result: PASS — Exploit blocked.

### Cross-user recipe deletion

- Method: DELETE
- Endpoint: /recipes/7
- Authenticated user: rbac_owner
- Actual status: 403 Forbidden
- Result: PASS — Exploit blocked.

Database verification confirmed that the unauthorized requests did not modify or delete the targeted recipe.

## 7. Additional Security Controls

- Environment-variable storage of JWT secrets.
- JWT signature and expiration validation.
- Centralized authentication middleware.
- Centralized ownership and administrator authorization middleware.
- Parameterized SQL queries.
- Server-controlled recipe ownership.
- Server-controlled user role assignment.
- Sensitive database and environment files excluded from Git.

## 8. Future Security Improvements

- Enforce private recipe visibility restrictions on GET endpoints.
- Implement stronger password requirements.
- Add login rate limiting.
- Configure HTTPS for production deployment.
- Implement token revocation.
- Strengthen request data validation.
- Disable Flask debug mode in production.
- Expand automated security regression testing.

## 9. Conclusion

The Recipe Box API successfully demonstrated authentication enforcement, cross-user write protection, and database integrity preservation in the documented tests.

Previously vulnerable anonymous and cross-user write operations are now blocked by authentication and authorization middleware.

The verified tests passed. Remaining evidence and future security improvements are documented separately.

This audit demonstrates the effectiveness of the tested security controls but does not establish that the entire application is vulnerability-free.
## Security Finding — Potential Private Recipe Information Disclosure

**Date discovered:** December 13, 2026

**Status:** OPEN — Requires access-control policy verification

**Classification:** Potential Broken Access Control (OWASP A01:2021)

**Endpoint:** GET /recipes

### Observed Behavior

During anonymous recipe browsing tests, the API returned recipe ID 3, which had its `is_public` attribute set to false. No authentication token was supplied.

### Potential Security Impact

If recipes marked private are intended to be accessible only to authorized users, the current behavior permits unauthorized information disclosure.

### Recommended Investigation

- Confirm the intended private-recipe visibility requirements.
- Review list and individual recipe retrieval endpoints.
- Evaluate cache behavior when responses depend on user authorization.
- Add acceptance tests for anonymous, owner, non-owner, and administrator access.
- Implement and verify corrective controls if the intended policy requires restricted visibility.

### Resolution Status

No corrective changes have been implemented. The observed exposure is confirmed, but its classification as an access-control defect depends on verification of the intended visibility policy.
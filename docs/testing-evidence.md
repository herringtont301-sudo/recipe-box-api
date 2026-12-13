
# Testing Application and Database Isolation

## Objective

Verify that independent Flask application instances use separate
databases and that testing operations do not alter development
recipe data.

## Environment Configuration

| Environment | Database | Testing |
|---|---|---|
| Development | recipes.db | False |
| Testing | test_recipes.db | True |

Both applications use the same application factory.

## Application Setup

```python
from app import create_app

dev_app = create_app("development")
test_app = create_app("testing")

dev_client = dev_app.test_client()
test_client = test_app.test_client()
```

## Verified Smoke Tests

| Request | Expected | Actual | Result |
|---|---|---|---|
| POST /users | 201 | 201 | PASS |
| POST /login | 200 | 200 | PASS |
| GET /recipes with JWT | 200 | 200 | PASS |
| POST /recipes with JWT | 201 | 201 | PASS |
| Development login with test credentials | 401 | 401 | PASS |

## Database Isolation Results

| Database | Before | After |
|---|---|---|
| Development | 10 | 10 |
| Testing | 0 | 1 |

Verified console output:

```text
DEV: 10
TEST: 1
DEV unchanged: True
```

The development recipe response remained identical after
creating a recipe in the testing application.

## Conclusion

- Independent Flask application instances verified.
- Separate database configurations verified.
- Testing recipe creation verified.
- Development recipe data remained unchanged.
- Test credentials were rejected by the development application.

## Testing Limitations

- GET /recipes is public and does not enforce JWT authentication.
- The testing database is persistent and does not automatically reset.
- User record isolation was not directly verified through SQL.
- No automated regression test suite was added in this lesson.

## Course Reference

BE105 - Advanced Backend Concepts and Microservices

Lesson: Build a Second App for Testing

Verified: December 10, 2026

---

# Cache Performance and Invalidation Testing

**Verified:** December 13, 2026

**Course:** BE105 – Advanced Backend Concepts and Microservices

**Project:** Recipe Box API
## Objective

Improve recipe retrieval performance through caching while maintaining data consistency and preserving existing API functionality.

## Cache Configuration

| Component | Configuration |
|---|---|
| Extension | Flask-Caching |
| Backend | SimpleCache |
| TTL | 30 seconds |
| Cached endpoint | GET /recipes |
| Cache key | view//recipes |
| Invalidation strategy | Targeted invalidation after successful writes |

## Performance Measurements

| Request | HTTP Status | Response Time |
|---|---|---|
| Cold | 200 | 6.421 ms |
| Warm | 200 | 4.197 ms |
| Expired | 200 | 6.731 ms |
| Rewarmed | 200 | 2.867 ms |

- Average cold response: 6.576 ms
- Average warm response: 3.532 ms
- Observed average response time reduction: 46.29%
- Average time saved: 3.044 ms

## Defect Report — Missing Cache Invalidation

**Classification:** Data consistency

**Affected file:** app/recipe_routes.py

**Root cause:** Successful database write operations did not invalidate the cached recipe list.

**Impact:** Users could receive stale recipe data until the 30-second cache expired.

### Defect Reproduction

| Test | Actual Result |
|---|---|
| Created recipe ID | 12 |
| Present before creation | False |
| Present immediately after creation | False |
| Present after cache expiration | True |

**Finding:** Stale-cache behavior successfully reproduced.

## Corrective Action

Added targeted cache invalidation after successful POST, PATCH and DELETE operations.

`cache.delete("view//recipes")`

Invalidation occurs after successful database writes and before returning successful HTTP responses.

## Post-Correction Verification

| Operation | Expected Behavior | Actual Result |
|---|---|---|
| POST | New recipe immediately visible | PASS |
| PATCH | Updated title immediately visible | PASS |
| DELETE | Deleted recipe immediately absent | PASS |
| Cache expiration | Stale data expires | PASS |

### Verified Runtime Evidence

**POST:**

- Created recipe ID: 13
- Present before creation: False
- Present immediately after creation: True

**PATCH:**

- Updated recipe ID: 13
- Previous title: Cache_Fix_20261213154704
- Updated title: Cache_Update_20261213154742
- Cache refreshed: True

**DELETE:**

- HTTP status: 204
- Present before deletion: True
- Present after deletion: False
- Cache refreshed: True

## Code Quality Validation

| Validation | Result |
|---|---|
| Code review | PASS |
| Duplicate unreachable return removed | PASS |
| Python syntax compilation | PASS |
| Git whitespace validation | PASS |

## Acceptance Regression Testing

| Metric | Result |
|---|---|
| Planned | 21 |
| Executed | 21 |
| Passed | 21 |
| Failed | 0 |
| Pending | 0 |
| Pass rate | 100% |

## Testing Limitations and Outstanding Findings

- Performance measurements represent two request pairs in a local development environment and are not a production benchmark.
- Timing alone does not independently establish cache hits.
- SimpleCache is process-local and is not a shared production cache.
- Original reproduction recipe ID 12 remains in the development database.
- Potential private-recipe information disclosure requires separate investigation.
- Concurrent write and cache consistency behavior has not been tested.

## Conclusion

Cache invalidation was successfully implemented and verified for all three write operations. The original stale-cache defect was resolved in the local development environment, and all 21 existing acceptance tests passed.

**Defect status:** Resolved and verified within the tested scope.
## Endpoint-Specific Rate Limiting and Security Testing

**Date:** December 13, 2026

**Objective:** Protect sensitive authentication endpoints against excessive automated requests while preserving normal API functionality.

### Implementation

- Installed and recorded Flask-Limiter==3.8.0.
- Configured IP-based request identification using `get_remote_address`.
- Initialized the limiter through the application factory.
- Configured in-memory rate-limit storage.
- Applied endpoint-specific limits without modifying existing authentication business logic.

### Rate-Limiting Policy

| Endpoint | Policy | Security purpose |
|---|---|---|
| POST /login | 5 requests per minute per IP | Reduce brute-force and automated credential guessing |
| POST /users | 10 requests per hour per IP | Reduce automated registration, spam, and resource abuse |
| GET /recipes | No configured rate limit | Preserve normal browsing accessibility |

### Runtime Security Testing

| Test ID | Test description | Expected result | Actual result | Status |
|---|---|---|---|---|
| RL-001 | Six consecutive invalid login requests | First five return 401; sixth returns 429 | Matched expected results | PASS |
| RL-002 | Twelve empty registration requests | First ten return 400; final two return 429 | Matched expected results | PASS |
| RL-003 | Anonymous browsing after registration limit exceeded | 200 OK with JSON recipe list | 200 OK with 11 recipe records | PASS |
| RL-004 | Login request after rate-limit window expired | 401 instead of 429 | 401 Unauthorized | PASS |

### Response Observations

- Login 429 response stated "5 per 1 minute."
- Registration 429 responses stated "10 per 1 hour."
- Default 429 responses used HTML rather than JSON.
- Rate-limit-specific response headers were absent.
- Recipe browsing remained accessible 42 seconds after the registration limit was exceeded.
- Login access recovered after the configured rate-limit window.

### Acceptance Regression Testing

Command: `python run_acceptance_tests.py`

- Planned: 21
- Executed: 21
- Passed: 21
- Failed: 0
- Pending: 0

The acceptance suite used an isolated application instance and disposable SQLite database. Rate limiting remained enabled during testing.

### Additional Validation

- Dependency compatibility: PASS
- Python compilation: PASS
- Git whitespace validation: PASS

### Known Limitations and Future Improvements

- In-memory rate-limit counters are process-local and reset when the server restarts.
- Shared storage, such as Redis, should be evaluated for multi-worker production deployments.
- IP-based limits may affect legitimate users sharing an IP address.
- Distributed attacks may bypass individual IP-based thresholds.
- Custom JSON 429 responses and rate-limit headers should be considered.
- Registration recovery after the full one-hour window was not tested.

### Conclusion

Endpoint-specific rate limiting successfully restricted excessive authentication requests while preserving recipe browsing and the existing API contract. All four targeted runtime test scenarios and all 21 acceptance tests passed within the tested local environment.
## Database Referential Integrity — DEF-FK-001

**Date:** December 13, 2026

### Defect Discovery

During the architectural review for the Recipe Favorites feature, SQLite foreign-key enforcement was found to be disabled.

### Root Cause

The database extension lacked connection-level configuration to enable SQLite foreign-key enforcement.

### Potential Impact

- Invalid references to nonexistent parent records.
- Orphaned database records.
- Failure of database-level cascade deletion.
- Compromised referential integrity.

### Preventive Measures

- Confirmed the development database location.
- Verified the current migration revision: `0a3b98be1235`.
- Created a timestamped database backup.
- Verified backup integrity: `ok`.
- Verified existing foreign-key violations: `[]`.

### Corrective Implementation

Modified `app/extensions.py` to register a SQLAlchemy connection event listener that enables `PRAGMA foreign_keys=ON` for new SQLite connections.

### Verified Testing Evidence

| Test ID | Description | Actual Result | Status |
|---|---|---|---|
| FK-001 | Python syntax validation | No errors | PASS |
| FK-002 | Foreign-key enforcement | Changed from 0 to 1 | PASS |
| FK-003 | Acceptance regression testing | 21/21 passed | PASS |
| FK-004 | Invalid foreign-key insertion | IntegrityError | PASS |

### Negative Test Evidence

Attempted to insert a recipe referencing nonexistent user ID `999999` using an isolated in-memory testing database.

The database rejected the operation with:

`sqlite3.IntegrityError: FOREIGN KEY constraint failed`

### Conclusion

Foreign-key enforcement was successfully implemented and verified within the tested application environment. All 21 existing acceptance tests continued to pass.

**Defect status:** RESOLVED within tested scope.

### Limitations

Database-level cascade deletion will require separate verification after implementation of the Favorite model. Independent SQLite connections outside SQLAlchemy are not covered by the application event listener.
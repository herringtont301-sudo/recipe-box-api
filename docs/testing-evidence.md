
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
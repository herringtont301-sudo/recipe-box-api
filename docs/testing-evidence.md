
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

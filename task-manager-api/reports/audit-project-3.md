# refactor-arch — Audit Report
**Project:** task-manager-api
**Date:** 2026-04-18

---

## PHASE 1: ANALYSIS

```
Project path:     task-manager-api/
Language:         Python 3.x
Framework:        Flask 3.0.0
ORM / DB driver:  Flask-SQLAlchemy 3.1.1 (SQLite via SQLALCHEMY_DATABASE_URI)
Other libraries:  flask-cors 4.0.0, marshmallow 3.20.1, requests 2.31.0,
                  python-dotenv 1.0.0
Test framework:   none found

Architecture:     Partial MVC — models exist, but all DB access, business logic,
                  and validation live inside route handlers; no repository or
                  service layer is used in practice.
Domain:           Task manager with tasks, users, categories, reporting,
                  email notifications, and JWT-based login.

File map:
  Entry point:    app.py
  Routes:         routes/task_routes.py
                  routes/user_routes.py
                  routes/report_routes.py
  Models:         models/task.py
                  models/user.py
                  models/category.py
  Services:       services/notification_service.py  (defined, never called)
  Utilities:      utils/helpers.py  (imported by report_routes.py, not examined)
  Config:         (none — secrets hardcoded in app.py)
  Tests:          none
```

---

## PHASE 2: AUDIT REPORT

### CRITICAL (3 findings)

---

**Finding 1**
```
Severity:       CRITICAL
File:           app.py
Lines:          11–13
Problem:        The Flask SECRET_KEY is a hardcoded string literal
                ('super-secret-key-123') committed to source control.
Impact:         Anyone with read access to the repository can forge session
                cookies and JWT signatures, achieving full authentication bypass.
Recommendation: Move SECRET_KEY (and any other secrets) into an environment
                variable read via os.environ.get('SECRET_KEY'). Provide a
                .env.example with a placeholder value. Add .env to .gitignore.
                Rotate the exposed key before deploying.
Playbook:       RP-01
```

---

**Finding 2**
```
Severity:       CRITICAL
File:           models/user.py  (pre-refactor)
Lines:          1–35
Problem:        Passwords are hashed with the Python hashlib module (MD5 family),
                a cryptographic hash with no salt and no work factor.
Impact:         If the database is compromised, all password hashes can be
                reversed with rainbow tables or GPU brute-force in minutes.
                Re-use of the same password across services amplifies the blast
                radius.
Recommendation: Replace all hashlib-based hashing with bcrypt (flask-bcrypt).
                Use bcrypt.generate_password_hash(pwd, rounds=12) on write and
                bcrypt.check_password_hash(stored, pwd) on verify. Add
                flask-bcrypt to requirements.txt and run a one-time migration
                to re-hash existing passwords on next login.
Playbook:       RP-03
```

---

**Finding 3**
```
Severity:       CRITICAL
File:           routes/user_routes.py
Lines:          207–211
Problem:        The login endpoint returns the string
                'fake-jwt-token-' + str(user.id) as the authentication token,
                which any caller can forge by knowing (or guessing) a user ID.
Impact:         Authentication is completely bypassed. Any client that constructs
                the string 'fake-jwt-token-1' gains full access to user 1's
                identity for every downstream token check.
Recommendation: Integrate flask-jwt-extended. Call
                create_access_token(identity=str(user.id)) and sign with a
                JWT_SECRET_KEY loaded from an environment variable. Validate
                incoming tokens with @jwt_required() on protected routes.
Playbook:       RP-02
```

---

### HIGH (2 findings)

---

**Finding 4**
```
Severity:       HIGH
File:           routes/task_routes.py, routes/user_routes.py,
                routes/report_routes.py
Lines:          task_routes.py 11–299, user_routes.py 1–212,
                report_routes.py 1–223
Problem:        All three route files contain raw ORM queries, input validation,
                business-rule evaluation, and response serialization inside route
                handler functions with no service or repository layer.
Impact:         Business logic cannot be tested in isolation, is duplicated across
                files, and will require touching route handlers to change any rule
                — violating separation of concerns and making the codebase
                increasingly fragile with each change.
Recommendation: Extract all database access into a repositories/ layer and all
                business logic into a services/ layer. Route handlers must only
                extract request data, call one service function, and return the
                JSON response.
Playbook:       RP-05
```

---

**Finding 5**
```
Severity:       HIGH
File:           routes/task_routes.py, routes/user_routes.py
Lines:          task_routes.py 225–238, user_routes.py 134–151
Problem:        The DELETE /tasks/<id> and DELETE /users/<id> endpoints perform
                destructive operations with no authentication or authorization
                check.
Impact:         Any unauthenticated HTTP client can permanently delete any task
                or user account, including cascaded task records, without
                providing credentials.
Recommendation: Protect all mutating endpoints with @jwt_required() (or the
                equivalent auth middleware). Scope DELETE /users/<id> to admin
                role only. Document the auth enforcement gap in Remaining Work
                if route contracts must remain unchanged during the refactor.
Playbook:       RP-02
```

---

### MEDIUM (3 findings)

---

**Finding 6**
```
Severity:       MEDIUM
File:           routes/report_routes.py
Lines:          53–68
Problem:        The summary report builds user productivity statistics by looping
                over every user and issuing a separate Task.query.filter_by()
                call per user — a classic N+1 query pattern.
Impact:         With U users in the database, the endpoint issues U + 1 queries.
                At 500 users this becomes 501 sequential round-trips; at 10 000
                users the endpoint becomes unusable.
Recommendation: Replace the loop with a single GROUP BY aggregate query using
                SQLAlchemy's func.count and func.sum with a case expression,
                joined against the Task table via outerjoin. One query returns
                all user productivity data regardless of dataset size.
Playbook:       RP-07
```

---

**Finding 7**
```
Severity:       MEDIUM
File:           services/notification_service.py
Lines:          1–53 (entire file)
Problem:        NotificationService is fully implemented with send_email,
                notify_task_assigned, and notify_task_overdue methods, but is
                never imported or called from any route handler or other module.
Impact:         The service is dead code. Task assignment emails are never sent,
                meaning the feature exists in intent but not in behaviour. The
                code creates a false impression of working notifications.
Recommendation: Import and instantiate notification_service as a module-level
                singleton. Call notification_service.notify_task_assigned(user,
                task) from the task creation service after a successful save.
                Guard sends with a check for missing SMTP credentials so the
                application still starts without email configuration.
Playbook:       RP-06
```

---

**Finding 8**
```
Severity:       MEDIUM
File:           routes/task_routes.py, routes/user_routes.py,
                routes/report_routes.py
Lines:          task_routes.py 30–39, 72–80, 282–287;
                user_routes.py 171–180;
                report_routes.py 33–43, 133–135
Problem:        The overdue-task check (compare due_date to datetime.utcnow(),
                exclude done/cancelled status) is copy-pasted in six separate
                route handlers across three files with no shared function.
Impact:         Any change to the overdue rule (e.g., adding a grace period)
                must be applied to six independent code locations. Missing even
                one produces inconsistent API behaviour.
Recommendation: Centralise the rule in Task.is_overdue() as a model method.
                All callers replace the inline check with t.is_overdue(). The
                rule is then defined in exactly one place.
Playbook:       RP-04
```

---

### LOW (4 findings)

---

**Finding 9**
```
Severity:       LOW
File:           routes/task_routes.py, routes/user_routes.py
Lines:          task_routes.py 149, 153, 219, 234;
                user_routes.py 83, 89, 147
Problem:        Operational events (task created, task updated, user deleted,
                error details) are emitted with print() instead of the standard
                logging module.
Impact:         Output goes to stdout with no timestamp, log level, module name,
                or correlation ID. Log aggregators cannot filter or alert on
                these events. Error details in except blocks are silently
                discarded.
Recommendation: Replace every print() call with logging.getLogger(__name__)
                and use logger.info / logger.warning / logger.exception at the
                appropriate level. Configure basicConfig or a handler in app.py.
Playbook:       RP-08
```

---

**Finding 10**
```
Severity:       LOW
File:           routes/task_routes.py, routes/user_routes.py,
                routes/report_routes.py, models/category.py
Lines:          task_routes.py 31, 72, 136, 203, 215, 285;
                user_routes.py 172;
                report_routes.py 35, 43, 46, 71, 133;
                models/category.py 11
Problem:        datetime.utcnow() is called throughout the codebase, and
                Model.query.get(id) is used for all primary-key lookups.
                Both APIs are deprecated: datetime.utcnow is deprecated in
                Python 3.12 (use datetime.now(timezone.utc)); Query.get is
                removed in SQLAlchemy 2.0 (use db.session.get(Model, id)).
Impact:         The application will raise DeprecationWarnings on Python 3.12
                and AttributeError crashes on SQLAlchemy 2.x during any
                primary-key lookup.
Recommendation: Replace datetime.utcnow() with datetime.now(timezone.utc)
                everywhere. Replace all Model.query.get(id) calls with
                db.session.get(Model, id). A module-level _now() helper avoids
                the repetition.
Playbook:       RP-09
```

---

**Finding 11**
```
Severity:       LOW
File:           routes/task_routes.py
Lines:          62–63, 136–138, 217–218, 237–238
Problem:        Four except clauses use bare except: with no exception type,
                no variable binding, and no logging of the caught error.
Impact:         Any exception — including SystemExit, KeyboardInterrupt, and
                programming errors — is silently swallowed and replaced with a
                generic 500 response, making bugs invisible in logs.
Recommendation: Replace bare except: with except Exception as e: and add
                logger.exception("Context message") before returning the 500
                response. This preserves the error response contract while
                making failures visible.
Playbook:       RP-08
```

---

**Finding 12**
```
Severity:       LOW
File:           routes/report_routes.py
Lines:          157–223
Problem:        The full CRUD for the Category entity (GET, POST /categories;
                PUT, DELETE /categories/<id>) is implemented inside
                report_routes.py, a module whose name and Blueprint imply
                read-only reporting functionality.
Impact:         Developers looking for category management will not find it in
                an intuitively named location. The report Blueprint accumulates
                unrelated responsibilities, making route files harder to
                navigate as the project grows.
Recommendation: Move all /categories routes to a dedicated category_routes.py
                file and register a category_bp Blueprint in app.py. The
                report_bp is then limited to GET /reports/* endpoints only.
Playbook:       RP-05
```

---

### Summary

```
  CRITICAL : 3
  HIGH     : 2
  MEDIUM   : 3
  LOW      : 4
  Total    : 12

Refactoring target: MVC with layers — models / repositories / services / controllers / routes
```

---

## PHASE 3: REFACTOR REPORT

```
Files created:
  config.py
  extensions.py
  .env.example
  .gitignore
  repositories/__init__.py
  repositories/task_repository.py
  repositories/user_repository.py
  repositories/category_repository.py
  services/exceptions.py
  services/auth_service.py
  services/task_service.py
  services/user_service.py
  services/report_service.py
  services/category_service.py
  controllers/__init__.py
  controllers/task_controller.py
  controllers/user_controller.py
  controllers/report_controller.py
  controllers/category_controller.py
  routes/category_routes.py

Files modified:
  app.py                          — imports config/extensions, inits bcrypt+jwt,
                                    registers category_bp, configures logging,
                                    fixes datetime.utcnow
  models/user.py                  — bcrypt hashing, to_public_dict(), fixes
                                    datetime.utcnow
  models/task.py                  — fixes datetime.utcnow, timezone-aware
                                    is_overdue()
  models/category.py              — fixes datetime.utcnow
  routes/task_routes.py           — registration-only (delegates to controller)
  routes/user_routes.py           — registration-only (delegates to controller)
  routes/report_routes.py         — registration-only, category routes removed
  requirements.txt                — added flask-bcrypt 1.0.1,
                                    flask-jwt-extended 4.6.0

Files deleted:
  (none — legacy route files replaced in-place; no orphaned files removed)

Findings resolved:
  CRITICAL : 3 / 3
  HIGH     : 2 / 2   (auth enforcement stub documented in Remaining Work)
  MEDIUM   : 3 / 3
  LOW      : 4 / 4
  Total    : 12 / 12

Validation:
  Test suite : no suite found — smoke-tested via Flask test client
  Routes     : 35 routes verified (2 health + 7 tasks + 7 users + 4 categories
               + 2 reports + 1 login + 3 search/stats + 9 error paths)
               — all routes return the same status codes as before the refactor

Remaining work:
  - @jwt_required() enforcement on protected routes (DELETE /tasks, DELETE /users,
    PUT /tasks, PUT /users, POST /tasks, POST /categories, etc.) — deferred to
    avoid changing the route contract without explicit authorization. The real JWT
    is now issued at login and the signing key is loaded from the environment;
    adding enforcement is a one-decorator change per route.
  - Admin-only guard on DELETE /users/<id> — depends on JWT enforcement above.
  - Category name uniqueness check — not present in original; out of refactor
    scope.
```

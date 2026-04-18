# refactor-arch

Refactor a legacy project toward a clean MVC architecture.
Runs in three sequential phases: Analysis → Audit → Refactor.
Pauses for explicit user confirmation before any file is modified.

---

## Invocation

```
/refactor-arch [path]
```

`path` is optional. If omitted, use the current working directory.
If the path points to a subdirectory, treat that subdirectory as the project root.

---

## Phase 1 — Analysis

**Goal:** Build a complete, factual picture of the project before touching anything.

### 1.1 Detect the stack

Read every file that declares dependencies or runtime configuration:

- Python: `requirements.txt`, `pyproject.toml`, `setup.py`, `Pipfile`
- Node: `package.json`, `package-lock.json`, `yarn.lock`
- Other: `go.mod`, `pom.xml`, `build.gradle`, `Gemfile`, `composer.json`

From those files extract:
- **Language** and version if declared
- **Web framework** (Flask, Express, Django, FastAPI, Fastify, Spring, etc.)
- **ORM / database driver** (SQLAlchemy, Sequelize, Prisma, raw sqlite3, psycopg2, etc.)
- **Validation / serialization libraries** (Marshmallow, Joi, Zod, Pydantic, etc.)
- **Auth libraries** (flask-jwt-extended, passport, jsonwebtoken, etc.)
- **Test framework** (pytest, jest, mocha, unittest, etc.)

### 1.2 Map the file structure

List every source file under the project root. Exclude `node_modules/`, `.venv/`, `__pycache__/`, `*.pyc`, `.git/`.

Group files by directory and note:
- Entry point(s): the file that starts the HTTP server
- Route/controller files: files that register URL patterns
- Model files: files that define data structures or ORM entities
- Service/business-logic files: files that contain domain logic
- Utility/helper files: shared functions with no framework coupling
- Configuration files: environment, database, secrets setup
- Test files: any `test_*`, `*_test.*`, `*.spec.*`, `*.test.*`

### 1.3 Identify the architectural style

Based on the file structure and code, classify the current architecture as one of:
- **Flat** — all logic in one or two files, no layering
- **Partial MVC** — some separation exists but layers bleed into each other
- **Monolithic class** — a single class owns all responsibilities (routes, DB, logic)
- **Layered MVC** — clear controllers / services / models / repositories

### 1.4 Identify the domain

Read the entry point and route files. From route paths, handler names, and model field names, infer the business domain (e.g., "e-commerce with products, users, and orders", "LMS with courses and enrollments", "task manager with tasks, users, and categories").

### 1.5 Output — Analysis Report

Print a structured summary:

```
=== PHASE 1: ANALYSIS ===

Project path:     <absolute path>
Language:         <language> <version if known>
Framework:        <framework> <version>
ORM / DB driver:  <library or "raw SQL">
Other libraries:  <comma-separated list>
Test framework:   <library or "none found">

Architecture:     <style from 1.3>
Domain:           <domain summary from 1.4>

File map:
  Entry point:    <file>
  Routes:         <file list>
  Models:         <file list>
  Services:       <file list>
  Utilities:      <file list>
  Config:         <file list>
  Tests:          <file list or "none">
```

---

## Phase 2 — Audit

**Goal:** Identify all architectural and code-quality problems with severity levels.
Read every source file identified in Phase 1 in full before making any findings.

### 2.1 Severity definitions

| Level    | Meaning |
|----------|---------|
| CRITICAL | Exploitable security vulnerability or data loss risk (SQL injection, hardcoded production secrets, unauthenticated destructive endpoints, reversible password storage) |
| HIGH     | Serious correctness or security flaw that will cause failures in production (fake auth tokens, God class owning all layers, race conditions, data permanently lost on restart) |
| MEDIUM   | Structural problem that degrades maintainability or performance significantly (N+1 queries, duplicated business logic across 3+ locations, validation helpers defined but unused, dead service classes) |
| LOW      | Code-quality issue with limited blast radius (bare except clauses, magic strings/numbers, print() used instead of logging, misplaced endpoints, unused imports) |

### 2.2 Anti-pattern checklist

For each item below, check whether it is present. If present, record a finding.

**Security**
- [ ] SQL built by string concatenation or f-string interpolation with user input (SQL injection)
- [ ] Passwords stored with MD5, SHA1, base64, or any reversible encoding (weak hashing)
- [ ] Secrets (API keys, passwords, tokens) hardcoded as string literals in source files
- [ ] Sensitive data (password hashes, internal keys) returned in API responses
- [ ] Unauthenticated endpoints that mutate or expose all data (no auth middleware)
- [ ] Fake or trivially forgeable authentication tokens

**Architecture**
- [ ] God class or God module: one unit owns DB setup, routing, business logic, and reporting
- [ ] No separation between HTTP layer and business logic (queries inside route handlers)
- [ ] No service layer: domain logic scattered across route handlers
- [ ] Route files importing and calling ORM/DB directly with no repository abstraction

**Data layer**
- [ ] N+1 query pattern: queries inside a loop over a query result
- [ ] Unbounded list queries with no pagination
- [ ] Multi-step mutations with no transaction or rollback on partial failure
- [ ] In-memory database with no persistence across restarts

**Code quality**
- [ ] Business rules (enums, limits, thresholds) duplicated as literals across 3+ files
- [ ] Validation logic duplicated between create and update handlers
- [ ] Helper/constant/service files defined but never imported anywhere
- [ ] Bare `except:` or `except Exception` with no logging of the caught error
- [ ] `print()` used for logging or notification simulation
- [ ] Response serialization done by hand when a serializer library is available
- [ ] Misplaced endpoints (e.g., CRUD for entity X inside a report or unrelated module)

### 2.3 For each finding record

```
Finding N
  Severity:       <CRITICAL | HIGH | MEDIUM | LOW>
  File:           <relative path>
  Lines:          <start–end>
  Problem:        <one sentence describing exactly what the code does wrong>
  Impact:         <one sentence on the consequence for security, correctness, or maintainability>
  Recommendation: <what to do instead — as many sentences as needed>
  Playbook:       <RP-id, e.g. RP-02 — omit if no matching entry exists>
```

### 2.4 Output — Audit Report

Print all findings grouped by severity (CRITICAL first, LOW last).
After all findings print a summary table:

```
=== PHASE 2: AUDIT REPORT ===

CRITICAL (<n> findings)
───────────────────────
Finding 1 ...
Finding 2 ...

HIGH (<n> findings)
───────────────────
...

MEDIUM (<n> findings)
─────────────────────
...

LOW (<n> findings)
──────────────────
...

Summary
───────
  CRITICAL : <n>
  HIGH     : <n>
  MEDIUM   : <n>
  LOW      : <n>
  Total    : <n>

Refactoring target: MVC with layers — models / repositories / services / controllers / routes
```

---

## Phase 2 → Phase 3 Gate

After printing the Audit Report, **stop and ask the user**:

```
Phase 2 complete. N findings identified (C critical, H high, M medium, L low).

Proposed refactoring target: clean MVC with the following layers:
  models/       — ORM entities, no business logic
  repositories/ — all database access, parameterized queries only
  services/     — domain logic, calls repositories, raises domain exceptions
  controllers/  — thin HTTP handlers, call services, return JSON responses
  routes/       — Blueprint/router registration only, no logic
  config/       — environment-loaded configuration, no hardcoded secrets
  utils/        — pure helper functions, no framework coupling

Proceed to Phase 3 (Refactor)? [yes / no / describe changes first]
```

Do not proceed until the user replies with **yes** or an equivalent affirmative.
If the user replies with changes or questions, address them, then ask again.
If the user replies no, stop and summarize what was found.

---

## Phase 3 — Refactor

**Goal:** Transform the project to clean MVC without breaking the application.

### 3.0 Pre-flight

Before writing any file:
1. Verify a test suite exists. If `pytest`, `jest`, `mocha`, or equivalent is configured, note the test command.
2. If no tests exist, state: "No test suite found. Post-refactor validation will rely on smoke-testing the server."
3. Snapshot the current list of routes (method + path) from the existing code. This is the behavioral contract that must be preserved.

### 3.1 Execution order

Apply changes in this sequence. Complete each step fully before starting the next.

**Step 1 — Configuration**
- Create `config.py` (Python) or `config.js` (Node).
- Move all hardcoded secrets, database URIs, ports, and environment-specific values into environment variable reads: `os.environ.get('SECRET_KEY')` / `process.env.SECRET_KEY`.
- Add a `.env.example` file listing every required variable with placeholder values.
- Add `.env` to `.gitignore` if not already present.
- Update the entry point to import from the new config module.

**Step 2 — Models**
- Ensure each domain entity has its own model file under `models/`.
- Models must contain only: field definitions, relationships, and pure instance methods (`to_dict`, `is_overdue`, `set_password`, `check_password`).
- Remove any database queries, business rules, or HTTP logic from model files.
- If password hashing uses MD5, SHA1, or base64: replace with `bcrypt` (Python: `flask-bcrypt`, Node: `bcryptjs`). Update `requirements.txt` or `package.json`.

**Step 3 — Repositories**
- Create a `repositories/` directory.
- Create one repository file per domain entity (e.g., `repositories/task_repository.py`).
- Move all database access into repository functions/methods.
- All queries must use parameterized form (ORM expressions, `?` placeholders, named parameters). String-concatenated SQL is not permitted.
- Repository functions take plain Python/JS values as arguments and return model instances or plain dicts. They must not import Flask request context or HTTP primitives.

**Step 4 — Services**
- Create a `services/` directory (or clean up the existing one if it exists but is unused).
- Create one service file per domain area (e.g., `services/task_service.py`, `services/auth_service.py`).
- Move all business logic from route handlers into service functions: validation, overdue calculation, discount logic, enrollment rules, notification triggers.
- Services call repositories. Services must not import Flask/Express request or response objects.
- Extract all magic-string enumerations and magic-number thresholds into module-level constants in the relevant service or a shared `constants.py` / `constants.js`.

**Step 5 — Controllers**
- Create a `controllers/` directory if the framework style supports it, or clean up existing handler functions.
- Controllers (route handler functions) must only: extract data from `request`, call one service function, handle the service result, return a JSON response.
- Maximum acceptable length for a single controller function: 15 lines.
- No database queries, business logic, or validation rules inside controllers.

**Step 6 — Routes**
- Route files must only register URL patterns and associate them with controller functions.
- No logic in route files beyond the registration call.
- For Flask: one Blueprint per domain registered in `app.py`.
- For Express: one Router per domain mounted in `app.js`.

**Step 7 — Fix CRITICAL and HIGH findings**
Address each CRITICAL and HIGH finding from Phase 2 that was not already resolved by Steps 1–6:
- Unauthenticated destructive endpoints: add an auth middleware stub and document what must be wired for production.
- Fake tokens: replace with a real signed JWT using the project's JWT library, or add the library if absent and update the dependency file.
- In-memory database: replace `:memory:` with a file path and a comment noting the production migration path.
- Orphaned records: add `ON DELETE CASCADE` constraints or explicit cleanup logic in the repository delete function.

**Step 8 — Fix MEDIUM and LOW findings**
- Remove all duplicated overdue / validation / serialization logic; replace with calls to the canonical version in models or services.
- Wire any service class that was defined but never instantiated.
- Replace all bare `except:` blocks with `except SpecificException as e:` and add `logger.exception(...)` or equivalent.
- Replace all `print()` logging with the framework's logger (`app.logger`, Node's `console.error` with structured output, or an injected logger).
- Move misplaced endpoints to their correct route file.

### 3.2 After all changes

**Validate structure:**
Run this checklist mentally against the modified file tree:
- [ ] No hardcoded secrets remain in any source file (`grep -r "password\|secret\|key" --include="*.py" --include="*.js"` as a guide — review hits manually)
- [ ] No raw SQL string concatenation remains
- [ ] No business logic inside route handler functions
- [ ] No database calls outside `repositories/`
- [ ] Each controller function is ≤ 15 lines
- [ ] All previously identified CRITICAL and HIGH findings are resolved

**Validate behavior:**
1. If a test suite exists, run it and report the result.
2. If no test suite exists, start the server and issue one HTTP request for each route in the snapshot taken in Step 3.0. Use the framework's built-in test client (Flask `app.test_client()`, Express `supertest`) if the server cannot be started in the sandbox.
3. Report any route that returns a different status code than before the refactor.

### 3.3 Output — Refactor Report

```
=== PHASE 3: REFACTOR REPORT ===

Files created:
  <list of new files>

Files modified:
  <list of modified files>

Files deleted:
  <list of deleted files, if any>

Findings resolved:
  CRITICAL : <n> / <total>
  HIGH     : <n> / <total>
  MEDIUM   : <n> / <total>
  LOW      : <n> / <total>

Validation:
  Test suite : <passed N/N | no suite found>
  Routes     : <N routes verified | list any that changed behavior>

Remaining work (if any):
  <list any finding intentionally deferred, with reason>
```

---

## Behavioral constraints

- **Never skip the Phase 2 → Phase 3 gate.** Even if the user originally asked to refactor, stop and confirm.
- **Never delete a file** without first verifying it is either empty, fully superseded by a new file, or explicitly approved for deletion by the user.
- **Never break the route contract.** Every route that existed before Phase 3 must still respond at the same method and path after Phase 3.
- **Never introduce new features.** Refactor only. If a feature was broken before (fake token, dead notification service), note it in Remaining Work but do not implement it unless the user asks.
- **One step at a time.** Complete each numbered step in Section 3.1 and verify it compiles / parses before moving to the next.
- **Report blockers immediately.** If a step cannot be completed (e.g., a missing dependency cannot be installed in the sandbox), stop, explain the blocker, and ask the user how to proceed.

# Audit Report — Project 2: LMS API (ecommerce-api-legacy)

**Date:** 2026-04-17
**Auditor:** refactor-arch skill
**Project path:** `ecommerce-api-legacy/`
**Language:** JavaScript (Node.js 22 / Express 4.18.2)
**Architecture before refactor:** Monolithic class — `AppManager` owned DB setup, routing, and all business logic with no layering
**Domain:** LMS (Learning Management System) — users, courses, enrollments, and payments

---

## Phase 1 — Analysis

| Field | Value |
|---|---|
| Language | JavaScript (Node.js — version not pinned) |
| Framework | Express ^4.18.2 |
| ORM / DB driver | sqlite3 ^5.1.6 (raw SQL, callback-based) |
| Other libraries | None |
| Test framework | None found |
| Architecture | Monolithic class |
| Domain | LMS (cursos, matrículas, usuários, pagamentos) |

### File map (before refactor)

| Role | File |
|---|---|
| Entry point | `src/app.js` |
| Routes + business logic + DB | `src/AppManager.js` |
| Config + utilities | `src/utils.js` |
| Models | (none) |
| Services | (none) |
| Repositories | (none) |
| Tests | (none) |

---

## Phase 2 — Audit Report

### CRITICAL (4 findings)

---

**Finding 1**
- **Severity:** CRITICAL
- **File:** `src/utils.js`
- **Lines:** 1–7
- **Problem:** Production secrets are hardcoded as object literals — a live payment gateway key (`pk_live_1234567890abcdef`), a DB master password (`senha_super_secreta_prod_123`), and an SMTP user are committed in plain text to source code.
- **Impact:** Any developer, CI runner, or attacker with repository read access can extract and abuse these credentials immediately; rotating them requires a code change and redeployment.
- **Recommendation:** Create `config.js` that reads each value from `process.env`, abort startup if a required variable is missing, and add a `.env.example` listing every variable name with placeholder values. Add `.env` to `.gitignore`.
- **Playbook:** RP-01
- **Status:** Resolved — `src/config.js` reads all values from `process.env` via `requireEnv()`; `.env.example` and `.gitignore` created; hardcoded literals deleted with `src/utils.js`.

---

**Finding 2**
- **Severity:** CRITICAL
- **File:** `src/utils.js`
- **Lines:** 17–23
- **Problem:** `badCrypto()` stores passwords by base64-encoding the plaintext 10,000 times and truncating to 10 characters — this is a reversible transform, not a hash, and produces only ~60 billion possible outputs.
- **Impact:** Stored "hashes" can be reversed to recover the original password; an attacker with database access can crack all passwords in seconds.
- **Recommendation:** Replace with bcrypt (bcryptjs, cost factor ≥ 12). Add `bcryptjs` to `package.json`. Provide `hashPassword()` and `checkPassword()` wrappers in the user model.
- **Playbook:** RP-03
- **Status:** Resolved — `src/models/User.js` uses `bcrypt.hashSync` (cost 12) and `bcrypt.compareSync`; `badCrypto()` deleted with `src/utils.js`; seed data re-hashed on first run.

---

**Finding 3**
- **Severity:** CRITICAL
- **File:** `src/AppManager.js`
- **Lines:** 80–129
- **Problem:** `GET /api/admin/financial-report` returns all courses, enrollments, student names, and payment amounts with no authentication or authorization check.
- **Impact:** Any unauthenticated caller can enumerate all users and their full payment history — a direct PII and financial data breach.
- **Recommendation:** Add an auth middleware that verifies a signed JWT and checks for an admin role before this handler runs. Document the required JWT setup.
- **Status:** Resolved — `requireAdmin` JWT middleware applied to `GET /api/admin/financial-report` in `src/routes/report.js`; returns 401 without a valid token.

---

**Finding 4**
- **Severity:** CRITICAL
- **File:** `src/AppManager.js`
- **Lines:** 131–137
- **Problem:** `DELETE /api/users/:id` deletes any user row by ID with no authentication, no authorization check, and no validation that the caller owns that account. The response text acknowledges the orphaned records left behind.
- **Impact:** Any unauthenticated request can permanently delete any user; enrollments and payments are left with dangling `user_id` foreign keys, corrupting the financial report.
- **Recommendation:** Require a valid admin JWT. Add `ON DELETE CASCADE` to the `enrollments` and `payments` FK constraints or issue explicit DELETE statements inside a transaction.
- **Status:** Resolved — `requireAdmin` JWT middleware applied to `DELETE /api/users/:id`; `ON DELETE CASCADE` defined on `enrollments.user_id` and `payments.enrollment_id`; smoke test confirmed 0 orphaned rows after delete.

---

### HIGH (3 findings)

---

**Finding 5**
- **Severity:** HIGH
- **File:** `src/AppManager.js`
- **Lines:** 4–141
- **Problem:** `AppManager` is a God class — it owns the SQLite connection, schema creation, seed data, route registration, checkout business logic, payment simulation, user creation, audit logging, and financial reporting all in one 142-line class.
- **Impact:** Every concern is coupled to every other: testing any single behaviour requires instantiating the full class with a live DB; adding a feature to one area risks breaking an unrelated area.
- **Recommendation:** Decompose into `database.js` (schema/seed), `repositories/` (one file per entity), `services/` (one file per domain area), `controllers/` (thin HTTP handlers), and `routes/` (URL registration only). Delete `AppManager.js` once all responsibilities have been moved.
- **Playbook:** RP-04
- **Status:** Resolved — `AppManager.js` deleted; responsibilities distributed across `database.js`, 6 repositories, 2 services, 3 controllers, 3 route files, and 1 auth middleware.

---

**Finding 6**
- **Severity:** HIGH
- **File:** `src/AppManager.js`
- **Lines:** 7
- **Problem:** The SQLite database is opened in-memory (`:memory:`) — all data is permanently destroyed every time the server process exits.
- **Impact:** Any restart loses all users, enrollments, and payment records; the application is unusable in any environment that is not always-on.
- **Recommendation:** Replace `:memory:` with a file path loaded from `process.env.DB_PATH` with a default of `./data/app.db`. Add a comment noting the production migration path.
- **Playbook:** RP-04
- **Status:** Resolved — `src/database.js` opens `config.dbPath` (env var `DB_PATH`, default `./data/app.db`); data directory created automatically at startup.

---

**Finding 7**
- **Severity:** HIGH
- **File:** `src/AppManager.js`
- **Lines:** 131–137
- **Problem:** Deleting a user leaves all related enrollment and payment rows intact with a dangling `user_id` foreign key. The response string explicitly acknowledges this: *"as matrículas e pagamentos ficaram sujos no banco."*
- **Impact:** Financial report queries over orphaned enrollments return "Unknown" for student name and silently corrupt revenue totals; referential integrity is permanently broken after any delete.
- **Recommendation:** Wrap the delete in a transaction that first removes dependent rows, or add `ON DELETE CASCADE` constraints to the schema DDL and enable `PRAGMA foreign_keys = ON`.
- **Status:** Resolved — `PRAGMA foreign_keys = ON` set on every connection; `ON DELETE CASCADE` on `enrollments.user_id` → `payments.enrollment_id` cascade chain eliminates orphans automatically.

---

### MEDIUM (3 findings)

---

**Finding 8**
- **Severity:** MEDIUM
- **File:** `src/AppManager.js`
- **Lines:** 89–128
- **Problem:** The financial-report handler fires 1 + N + N×2 database queries (1 for all courses, N for enrollments per course, 2 per enrollment for user and payment) using nested callbacks with manual async counters.
- **Impact:** For M courses with K enrollments each, this is O(M×K×2) round-trips; the callback complexity also makes the code extremely fragile — a single errored query silently corrupts the pending counter.
- **Recommendation:** Replace with a single LEFT JOIN query that aggregates revenue and student list per course in one SQL statement inside a repository function.
- **Playbook:** RP-05
- **Status:** Resolved — `src/repositories/reportRepository.js` issues a single 4-table LEFT JOIN; `src/services/reportService.js` aggregates the flat rows in memory using a `Map`.

---

**Finding 9**
- **Severity:** MEDIUM
- **File:** `src/AppManager.js`
- **Lines:** 28–78
- **Problem:** All checkout business logic (input validation, course lookup, user lookup/creation, payment simulation, enrollment insertion, audit logging, cache update) is embedded directly inside the route handler callback with no service or repository abstraction.
- **Impact:** The checkout flow cannot be unit-tested without spinning up an HTTP server and a live database; any change to the flow requires editing a 50-line deeply-nested callback chain.
- **Recommendation:** Extract into a `checkoutService.js` function that accepts a plain DTO, calls repository functions, and throws typed domain errors. The controller calls the service and maps errors to HTTP status codes.
- **Playbook:** RP-04
- **Status:** Resolved — `src/services/checkoutService.js` owns the full checkout flow; `src/controllers/checkoutController.js` is 20 lines and contains no business logic.

---

**Finding 10**
- **Severity:** MEDIUM
- **File:** `src/utils.js`
- **Lines:** 10, 25
- **Problem:** `totalRevenue` is declared and exported from `utils.js` but is never imported or incremented anywhere in the codebase — the financial report computes revenue manually inside the handler instead.
- **Impact:** Suggests an incomplete or abandoned implementation; the variable adds confusion about where revenue tracking is supposed to live.
- **Recommendation:** Remove `totalRevenue` from `utils.js`. Revenue aggregation belongs in a repository aggregate query.
- **Playbook:** RP-06
- **Status:** Resolved — `utils.js` deleted entirely; revenue is aggregated via the JOIN query in `reportRepository.js`.

---

### LOW (3 findings)

---

**Finding 11**
- **Severity:** LOW
- **File:** `src/AppManager.js`, `src/utils.js`
- **Lines:** `AppManager.js` 45 (logs payment gateway key with card number); `utils.js` 13
- **Problem:** `console.log()` is used for operational logging, including a line that emits the live payment gateway key alongside the card number being processed on every checkout.
- **Impact:** Log output has no timestamp, level, or structured format; the payment gateway key is written to stdout on every transaction, increasing exposure risk.
- **Recommendation:** Replace with structured logging. Remove the line that logs the payment key entirely — gateway calls must never be logged with credentials.
- **Playbook:** RP-07
- **Status:** Resolved — gateway key logging removed; `console.error` used only for unexpected errors in controllers; startup message retained as `console.log`.

---

**Finding 12**
- **Severity:** LOW
- **File:** `src/AppManager.js`
- **Lines:** 29–33
- **Problem:** Checkout request fields are extracted into single-letter or abbreviated variables: `u` (username), `e` (email), `p` (password), `cid` (courseId), `cc` (cardNumber).
- **Impact:** Variable names provide no context; a reader cannot tell what `cc` or `cid` are without tracing back to the request body schema.
- **Recommendation:** Use descriptive names via destructuring: `const { usr: userName, eml: email, pwd: password, c_id: courseId, card: cardNumber } = req.body`.
- **Status:** Resolved — `src/controllers/checkoutController.js` uses fully descriptive names via destructuring.

---

**Finding 13**
- **Severity:** LOW
- **File:** `src/utils.js`
- **Lines:** 1–25
- **Problem:** Configuration values (secrets, ports, gateway keys) and utility functions (`logAndCache`, `badCrypto`) are co-located in the same module.
- **Impact:** Any file that needs only configuration must import the utility functions and vice versa; makes it harder to replace either independently.
- **Recommendation:** Split into `config.js` (environment variable reads only) and a `utils.js` containing only pure helper functions with no framework coupling.
- **Playbook:** RP-01
- **Status:** Resolved — `src/config.js` contains only env-var reads; `utils.js` deleted (its helpers were either removed or replaced by proper layer functions).

---

## Summary

| Severity | Count | Resolved |
|---|---|---|
| CRITICAL | 4 | 4 / 4 |
| HIGH | 3 | 3 / 3 |
| MEDIUM | 3 | 3 / 3 |
| LOW | 3 | 3 / 3 |
| **Total** | **13** | **13 / 13** |

## Remaining Work

| Item | Detail |
|---|---|
| Login endpoint | `POST /api/auth/login` is not implemented. Admin JWT tokens must currently be issued manually (`node -e "jwt.sign(...)"` with `JWT_SECRET`). A real login endpoint with bcrypt credential verification is required before production deployment. The middleware infrastructure (`src/middleware/auth.js`) is already in place. |
| npm audit vulnerabilities | `npm audit` reports 9 vulnerabilities (2 low, 1 moderate, 6 high) in transitive dependencies of `sqlite3` (express, tar, glob). Run `npm audit fix` to resolve non-breaking ones; review the 6 high-severity items before production deployment. |

## Validation

- **Test suite:** No suite found — validation performed via HTTP smoke tests against the running server
- **Routes verified:** 3 / 3
  - `POST /api/checkout` → 200 `{"msg":"Sucesso","enrollment_id":2}` ✓
  - `GET /api/admin/financial-report` (with JWT) → 200 JSON report with correct revenue ✓
  - `GET /api/admin/financial-report` (no JWT) → 401 ✓
  - `DELETE /api/users/:id` (with JWT) → 200; 0 orphaned enrollments/payments confirmed ✓

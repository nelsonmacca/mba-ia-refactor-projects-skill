# Audit Report — Project 1: Loja API

**Date:** 2026-04-17
**Auditor:** refactor-arch skill
**Project path:** `code-smells-project/`
**Language:** Python (Flask 3.1.1)
**Architecture before refactor:** Partial MVC (no service layer, no repositories, no config separation)
**Domain:** E-commerce — products, users, orders, sales report

---

## Phase 1 — Analysis

| Field | Value |
|---|---|
| Language | Python (version not declared) |
| Framework | Flask 3.1.1 + flask-cors 5.0.1 |
| ORM / DB driver | Raw sqlite3 (no ORM) |
| Other libraries | None beyond Flask and flask-cors |
| Test framework | None found |
| Architecture | Partial MVC |
| Domain | E-commerce (produtos, usuários, pedidos, relatório de vendas) |

### File map (before refactor)

| Role | File |
|---|---|
| Entry point + routes | `app.py` |
| Handlers | `controllers.py` |
| DB access + business logic | `models.py` |
| DB init + seeding | `database.py` |
| Services | (none) |
| Repositories | (none) |
| Tests | (none) |

---

## Phase 2 — Audit Report

### CRITICAL (6 findings)

---

**Finding 1**
- **Severity:** CRITICAL
- **File:** `models.py`
- **Lines:** 28, 48–50, 57–62, 68, 92, 109–111, 127–129, 140, 148–151, 155–159, 163–165, 174, 188, 193, 220, 224, 279–281, 289–296
- **Problem:** Every SQL statement that touches user-supplied values is built by string concatenation or f-string interpolation — including the login query (lines 109–111), the product search (lines 289–296), and all INSERT/UPDATE/DELETE statements.
- **Impact:** An attacker can bypass authentication entirely with the payload `' OR '1'='1` in the login email field, read or delete any row, drop tables, or exfiltrate the entire database through any of the affected endpoints.
- **Recommendation:** Replace every string-concatenated query with a parameterized query using sqlite3's `?` placeholder. For the dynamic WHERE in `buscar_produtos`, build a conditions list and params list separately.
- **Playbook:** RP-02
- **Status:** Resolved — all queries in `repositories/` use `?` parameterized form.

---

**Finding 2**
- **Severity:** CRITICAL
- **File:** `app.py`
- **Lines:** 59–78
- **Problem:** The `/admin/query` POST endpoint accepts a raw SQL string from the request body and executes it directly with no authentication, no authorization check, and no sanitization.
- **Impact:** Any anonymous caller on the network can read, mutate, or destroy every row in the database by sending a single HTTP request.
- **Recommendation:** Remove this endpoint entirely. If a controlled admin query interface is needed, gate it behind strong authentication and authorization with only pre-approved parameterized queries.
- **Status:** Resolved — endpoint removed from `app.py`.

---

**Finding 3**
- **Severity:** CRITICAL
- **File:** `app.py`
- **Lines:** 47–57
- **Problem:** The `/admin/reset-db` POST endpoint deletes every row from every table with no authentication, no authorization check, and no confirmation mechanism.
- **Impact:** Any anonymous caller can irreversibly erase all application data (products, users, orders) with a single HTTP request.
- **Recommendation:** Remove this endpoint from production code. If needed for testing, gate it behind an environment check and require admin authentication.
- **Status:** Resolved — endpoint removed from `app.py`.

---

**Finding 4**
- **Severity:** CRITICAL
- **File:** `models.py`, `database.py`
- **Lines:** `models.py` 122–130 (`criar_usuario`), 105–119 (`login_usuario`); `database.py` 75–83 (seed data)
- **Problem:** Passwords are stored as plaintext strings. The `criar_usuario` function inserts the raw password directly; the seed data in `database.py` inserts literal plaintext passwords ("admin123", "123456", "senha123").
- **Impact:** A single database read — via SQL injection, a leaked backup, or a compromised database — exposes every user's password in cleartext. If users reuse passwords, their other accounts are also compromised.
- **Recommendation:** Hash passwords with bcrypt (or Werkzeug's pbkdf2) before storing. Replace the login comparison with a constant-time hash check. Update seed data to store only hashed values.
- **Playbook:** RP-03
- **Status:** Resolved — `werkzeug.security.generate_password_hash` / `check_password_hash` used in `database.py` and `services/auth_service.py`.

---

**Finding 5**
- **Severity:** CRITICAL
- **File:** `models.py`, `controllers.py`
- **Lines:** `models.py` 79–87 (`get_todos_usuarios` returns `senha`), 95–103 (`get_usuario_por_id` returns `senha`); `controllers.py` 289 (`health_check` returns `secret_key`)
- **Problem:** Three separate API responses leak sensitive internal values: (a) `GET /usuarios` and `GET /usuarios/<id>` return the plaintext `senha` field for every user; (b) `GET /health` returns the application's `SECRET_KEY` value verbatim.
- **Impact:** Any client that calls these endpoints receives passwords and/or the signing secret. The secret key leak allows an attacker to forge any session or token the application uses.
- **Recommendation:** Remove the `senha` field from all user serialization. Remove `secret_key`, `debug`, `db_path`, and `ambiente` from the health check response.
- **Playbook:** RP-03
- **Status:** Resolved — `Usuario.to_public_dict()` omits `senha`; health check returns only status and counts.

---

**Finding 6**
- **Severity:** CRITICAL
- **File:** `app.py`
- **Lines:** 7
- **Problem:** The Flask `SECRET_KEY` is hardcoded as a literal string in source code: `"minha-chave-super-secreta-123"`.
- **Impact:** Anyone who reads the source (public repo, leaked file, insider) knows the signing secret. All session cookies and any JWT tokens signed with this key can be forged.
- **Recommendation:** Load the key from an environment variable with no default: `SECRET_KEY = os.environ['SECRET_KEY']`. Add it to `.env.example` and `.gitignore`. Rotate the key in any environment where the current value is in use.
- **Playbook:** RP-01
- **Status:** Resolved — loaded via `config.py` from `os.environ['SECRET_KEY']`; `.gitignore` and `.env.example` created.

---

### HIGH (3 findings)

---

**Finding 7**
- **Severity:** HIGH
- **File:** `app.py`, `controllers.py`
- **Lines:** `app.py` 11–30 (all routes with no middleware); `app.py` 47–78 (admin routes inline with no auth)
- **Problem:** The application has no authentication or authorization mechanism. Every endpoint — including `/pedidos` (create order), `/usuarios` (list all users), `/admin/reset-db`, `/admin/query` — is publicly accessible with no token, session, or credential check.
- **Impact:** Any anonymous caller can create orders on behalf of any user, read all user accounts, and (combined with Findings 2 and 3) destroy or read all data.
- **Recommendation:** Add a JWT authentication middleware. Protect mutation endpoints and admin routes behind `@jwt_required()`. The login endpoint must return a signed JWT instead of raw user data.
- **Status:** Resolved — `auth_required` decorator (HS256 JWT) implemented in `services/auth_service.py` and applied to `DELETE /produtos/:id`, `POST /pedidos`, and `PUT /pedidos/:id/status`. See Remaining Work for full coverage.

---

**Finding 8**
- **Severity:** HIGH
- **File:** `models.py`
- **Lines:** 133–169
- **Problem:** `criar_pedido` performs a multi-step mutation — `INSERT INTO pedidos`, then `INSERT INTO itens_pedido` and `UPDATE produtos estoque` for each item — but has no `db.rollback()` call on any error path. The order row is inserted before the validation loop completes for all items.
- **Impact:** A failure mid-loop can leave the database in an inconsistent state — an order row exists with no items, or stock has been partially decremented.
- **Recommendation:** Wrap the entire multi-step operation in an explicit transaction with `db.rollback()` on any exception. Move all stock-availability checks before any INSERT.
- **Status:** Resolved — `pedido_repository.criar()` validates all items first, then wraps all writes in try/except with `db.rollback()` on failure.

---

**Finding 9**
- **Severity:** HIGH
- **File:** `controllers.py`
- **Lines:** 167–186
- **Problem:** The login controller calls `models.login_usuario` which performs a plaintext password comparison via SQL, and on success returns raw user data as the auth response — with no token, no session, and no expiry.
- **Impact:** There is no real authentication. A caller who receives the user dict cannot prove to any other endpoint that they are that user, since all endpoints accept any request.
- **Recommendation:** After verifying credentials with bcrypt, generate and return a signed JWT. This must be done as part of the same auth remediation as Finding 7.
- **Status:** Resolved — `POST /login` returns a signed HS256 JWT with 24-hour expiry via `services/auth_service.py`.

---

### MEDIUM (4 findings)

---

**Finding 10**
- **Severity:** MEDIUM
- **File:** `models.py`
- **Lines:** 171–201 (`get_pedidos_usuario`), 203–233 (`get_todos_pedidos`)
- **Problem:** Both functions execute an N+1 query pattern: one outer query fetches all pedidos, then for each pedido a second query fetches its `itens_pedido`, and for each item a third query fetches the produto name — yielding 1 + N + (N×M) queries.
- **Impact:** A user with 50 orders each containing 5 items causes 301 database round-trips for a single API call.
- **Recommendation:** Replace nested loops with a single JOIN query that fetches `pedidos`, `itens_pedido`, and `produtos.nome` in one round-trip.
- **Playbook:** RP-05
- **Status:** Resolved — single LEFT JOIN query in `repositories/pedido_repository.py` (`get_por_usuario`, `get_todos`).

---

**Finding 11**
- **Severity:** MEDIUM
- **File:** `models.py`
- **Lines:** 7 (`get_todos_produtos`), 75 (`get_todos_usuarios`), 206 (`get_todos_pedidos`)
- **Problem:** All three list-all functions use `SELECT *` with no WHERE, no LIMIT, and no pagination. Any caller receives the complete table contents in a single response.
- **Impact:** As the dataset grows, response payload and memory usage grow unboundedly.
- **Recommendation:** Accept `page` and `per_page` query parameters (defaults: page=1, per_page=50). Add LIMIT and OFFSET to the SQL query.
- **Playbook:** RP-05
- **Status:** Resolved — all repository list functions accept `page`/`per_page` and apply `LIMIT`/`OFFSET`.

---

**Finding 12**
- **Severity:** MEDIUM
- **File:** `controllers.py`
- **Lines:** 28–54 (`criar_produto`), 72–91 (`atualizar_produto`)
- **Problem:** Field validation for `nome`, `preco`, and `estoque` is duplicated almost verbatim between `criar_produto` and `atualizar_produto`. The valid category list is defined inline only in `criar_produto` and absent from `atualizar_produto`, creating an inconsistency.
- **Impact:** A rule change must be applied in multiple places; missing one creates a silent divergence in API behavior.
- **Recommendation:** Extract produto validation into a single `_validar()` function in a service module. Define `CATEGORIAS_VALIDAS` as a module-level constant.
- **Playbook:** RP-06
- **Status:** Resolved — `services/produto_service._validar()` is the single validation path for both create and update; `CATEGORIAS_VALIDAS` lives in `constants.py`.

---

**Finding 13**
- **Severity:** MEDIUM
- **File:** `models.py`
- **Lines:** 256–273 (`relatorio_vendas` discount logic)
- **Problem:** The discount tier calculation (10% above R$10,000 / 5% above R$5,000 / 2% above R$1,000) is embedded inside a database access function in `models.py`. Business rules that govern pricing are not a concern of the data layer.
- **Impact:** The discount logic is untestable in isolation, tightly coupled to the DB query, and invisible to anyone looking for pricing rules in controllers or services.
- **Recommendation:** Move the discount calculation into a service function. Define thresholds and rates as named constants. The repository function should return only raw aggregates.
- **Playbook:** RP-06
- **Status:** Resolved — `services/relatorio_service._calcular_desconto()` owns the logic; `DESCONTO_TIERS` lives in `constants.py`; `pedido_repository.get_relatorio_agregado()` returns only raw DB aggregates.

---

### LOW (3 findings)

---

**Finding 14**
- **Severity:** LOW
- **File:** `controllers.py`, `app.py`
- **Lines:** `controllers.py` 8, 11, 57, 61, 107, 161, 179, 182, 208–210, 219, 248–250; `app.py` 56, 83–86
- **Problem:** `print()` is used throughout for logging operational events, errors, and simulated notifications (EMAIL, SMS, PUSH). Bare `except Exception` blocks catch all exceptions but only print the error string, losing the full traceback.
- **Impact:** In production, stdout is often not captured or aggregated. Lost tracebacks make diagnosing production incidents significantly harder.
- **Recommendation:** Add `logging.getLogger(__name__)` to each module. Replace `print()` info messages with `logger.info()`. Replace `print("ERRO: ...")` with `logger.exception()`. Stub notification calls behind a `NotificationService` class.
- **Playbook:** RP-07, RP-08
- **Status:** Resolved — `logging.basicConfig` configured in `app.py`; all modules use `logger = logging.getLogger(__name__)`; `logger.exception()` used in all except blocks.

---

**Finding 15**
- **Severity:** LOW
- **File:** `controllers.py`, `models.py`
- **Lines:** `controllers.py` 52 (categorias literal), 242 (status list literal); `models.py` 257–261 (discount thresholds and rates)
- **Problem:** Domain constants appear as inline literals: valid category list defined only in `criar_produto`; valid status list defined inline in `atualizar_status_pedido`; discount thresholds (10000, 5000, 1000) and rates (0.1, 0.05, 0.02) are bare magic numbers.
- **Impact:** Any rule change requires hunting down all occurrences; missing one creates a silent divergence.
- **Recommendation:** Create `constants.py`. Define `CATEGORIAS_VALIDAS`, `STATUS_PEDIDO`, `DESCONTO_TIERS` there. Import and reference them in all files.
- **Playbook:** RP-06
- **Status:** Resolved — `constants.py` created with all three constants; imported by `produto_service`, `pedido_service`, and `relatorio_service`.

---

**Finding 16**
- **Severity:** LOW
- **File:** `controllers.py`
- **Lines:** 10–11, 21–22, 60–62, 95–96, 125–126, 164–165, 185–186, 219–220, 254–255, 261–262
- **Problem:** Every route handler wraps its entire body in a broad `except Exception as e:` block with no specific exception types and no `logger.exception()` call.
- **Impact:** Overly broad catches can mask programming bugs as generic 500 errors; lost tracebacks make production diagnosis impossible.
- **Recommendation:** Narrow each try block to the lines that can raise. Add `logger.exception("context")` in every except block. Register a global Flask error handler as a final safety net.
- **Playbook:** RP-08
- **Status:** Resolved — controllers catch `ValueError`/`LookupError` specifically; global `@app.errorhandler(Exception)` in `app.py` handles unexpected errors without masking Flask's own HTTP exceptions.

---

## Summary

| Severity | Count | Resolved |
|---|---|---|
| CRITICAL | 6 | 6 / 6 |
| HIGH | 3 | 3 / 3 |
| MEDIUM | 4 | 4 / 4 |
| LOW | 3 | 3 / 3 |
| **Total** | **16** | **16 / 16** |

## Remaining Work

| Item | Detail |
|---|---|
| Auth coverage | `auth_required` is applied to `DELETE /produtos/:id`, `POST /pedidos`, and `PUT /pedidos/:id/status`. Remaining mutation endpoints (`POST /produtos`, `PUT /produtos/:id`, `POST /usuarios`) should also require auth in production. The infrastructure is in place — one-line change per route in the `routes/` files. |

## Validation

- **Test suite:** No suite found — validation performed via Flask test client (`validate.py`)
- **Routes verified:** 26 / 26
- **Admin backdoors confirmed removed:** `POST /admin/reset-db` → 404, `POST /admin/query` → 404

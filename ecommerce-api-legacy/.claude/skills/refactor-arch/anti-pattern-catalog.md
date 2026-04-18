# Anti-Pattern Catalog

Reference catalog for the `refactor-arch` skill.
Each entry defines a detectable anti-pattern, its severity, how to spot it, why it is harmful, and a minimal code example.
Patterns are technology-agnostic unless a specific framework is named.

Severity scale: **CRITICAL** → **HIGH** → **MEDIUM** → **LOW**

---

## CRITICAL

---

### AP-01 · SQL Injection via String Concatenation

**Severity:** CRITICAL

**Detection signals**
- SQL strings built with `+`, `%`, `.format()`, or f-strings containing variables derived from request data
- `cursor.execute("SELECT ... WHERE id = " + str(id))`
- Dynamic `WHERE` clauses assembled in loops from query-string parameters
- Any raw SQL that touches `request.args`, `req.body`, `req.params`, or equivalent

**Why it is harmful**
An attacker controls the final SQL statement. They can bypass authentication (`' OR '1'='1`), dump every table, delete rows, or (on some engines) execute OS commands. The vulnerability exists in every query that follows this pattern, not just one.

**Example (Python — vulnerable)**
```python
# AP-01: user input concatenated directly into SQL
cursor.execute("SELECT * FROM users WHERE email = '" + email + "' AND password = '" + pwd + "'")
```

**Example (Python — correct)**
```python
cursor.execute("SELECT * FROM users WHERE email = ? AND password = ?", (email, pwd))
```

---

### AP-02 · Reversible or Broken Password Storage

**Severity:** CRITICAL

**Detection signals**
- `hashlib.md5(...)`, `hashlib.sha1(...)` applied to passwords
- `base64.b64encode(...)` used as "encryption"
- A loop that repeats base64 encoding N times (obfuscation, not cryptography)
- No salt: two users with the same password produce the same stored value
- Passwords stored in plain text

**Why it is harmful**
MD5 and SHA1 are not password-hashing algorithms; they are fast digest functions. A GPU can test billions of MD5 candidates per second. Without a salt, a single rainbow table cracks every account simultaneously. Reversible encodings like base64 can be decoded instantly. A single database leak compromises every user's credentials.

**Example (Python — vulnerable)**
```python
# AP-02: MD5 without salt — broken
self.password = hashlib.md5(pwd.encode()).hexdigest()
```

**Example (Node — vulnerable)**
```js
// AP-02: base64 loop — fully reversible, not cryptographic
for (let i = 0; i < 10000; i++) hash += Buffer.from(pwd).toString('base64').substring(0, 2);
```

**Example (Python — correct)**
```python
from flask_bcrypt import Bcrypt
bcrypt = Bcrypt()
self.password = bcrypt.generate_password_hash(pwd, rounds=12).decode('utf-8')
```

---

### AP-03 · Hardcoded Secrets in Source Code

**Severity:** CRITICAL

**Detection signals**
- String literals assigned to variables named `secret_key`, `api_key`, `db_pass`, `smtp_password`, `token`, `private_key`
- `pk_live_`, `sk_live_`, `Bearer `, `ghp_`, `AKIA` prefixes anywhere in source
- `config` objects with credential fields defined directly in `.js` / `.py` files
- Secrets returned in HTTP responses (e.g., a health-check endpoint that echoes `SECRET_KEY`)

**Why it is harmful**
Any credential committed to version control is permanently exposed — to every contributor, every CI system, every fork, and any future repository leak. Live payment keys can be used to charge or refund money. SMTP credentials enable spam campaigns. Rotating a leaked key is expensive and incomplete if the git history is not also scrubbed.

**Example (Python — vulnerable)**
```python
# AP-03: live secret in source
app.config['SECRET_KEY'] = 'minha-chave-super-secreta-123'
config = {'payment_key': 'pk_live_1234567890abcdef', 'db_pass': 'senha_super_secreta_prod_123'}
```

**Example (Python — correct)**
```python
import os
app.config['SECRET_KEY'] = os.environ['SECRET_KEY']  # fails loudly if not set
```

---

## HIGH

---

### AP-04 · God Class / God Module

**Severity:** HIGH

**Detection signals**
- A single class or module that: initializes the database schema, registers HTTP routes, processes payments, enforces business rules, and generates reports
- File longer than ~300 lines with functions from completely unrelated domains
- Class constructor that opens a DB connection, seeds data, and configures middleware
- A module named `app.js`, `AppManager`, `models.py`, or similar that contains all project logic

**Why it is harmful**
Every concern is entangled. Changing the payment logic risks breaking the report logic because both live in the same method call chain. Unit testing any one concern requires instantiating the entire application. The class accumulates new responsibilities over time because there is nowhere else to put them. Onboarding a new developer requires understanding the entire file before touching any part of it.

**Example (Node — vulnerable)**
```js
// AP-04: one class owns DB init, routing, payment, enrollment, and reporting
class AppManager {
    initDb()          { /* creates tables, seeds data */ }
    setupRoutes(app)  { /* registers /checkout, /report, /delete — all inline */ }
    // checkout handler: validates input, creates user, charges card, inserts enrollment, writes audit log
    // financial report: nested callbacks across courses → enrollments → users → payments
}
```

**Example (target structure)**
```
database.js          — connection only
repositories/        — one file per entity, DB access only
services/checkout.js — payment + enrollment logic
services/report.js   — aggregation logic
controllers/         — thin HTTP handlers
routes/              — URL registration only
```

---

### AP-05 · Fake or Trivially Forgeable Authentication

**Severity:** HIGH

**Detection signals**
- Token constructed as `'fake-jwt-token-' + str(user.id)` or similar predictable string
- No middleware that verifies a token on incoming requests
- Role or `active` fields defined on the user model but never checked by any route handler
- Auth-related functions (`is_admin()`, `check_token()`) defined but never called
- `@login_required`, `@jwt_required`, or equivalent decorators absent from all routes

**Why it is harmful**
The application appears authenticated (login endpoint exists, tokens are issued, roles are stored) but any anonymous caller can access, modify, or delete any resource by omitting or guessing the token. The forgeable token is worse than no auth: it creates false confidence while providing zero protection. Privilege escalation is trivial — increment the user ID in the token string.

**Example (Python — vulnerable)**
```python
# AP-05: token is the user's ID, prefixed with a fixed string
return jsonify({'token': 'fake-jwt-token-' + str(user.id)}), 200

# No route verifies any token — all endpoints are open
@task_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):  # no @jwt_required or equivalent
    ...
```

**Example (Python — correct)**
```python
from flask_jwt_extended import create_access_token, jwt_required

return jsonify({'token': create_access_token(identity=user.id)}), 200

@task_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    ...
```

---

### AP-06 · Unauthenticated Destructive or Administrative Endpoints

**Severity:** HIGH

**Detection signals**
- Routes named `/admin/reset-db`, `/admin/query`, `/debug/*`, `/internal/*` with no auth guard
- An endpoint that accepts a raw SQL string from the request body and executes it
- A `DELETE` endpoint that truncates multiple tables
- Admin routes registered in `app.py` / `app.js` without any middleware check

**Why it is harmful**
A `/admin/query` endpoint that executes arbitrary SQL is a complete remote-code-execution primitive — it subsumes every SQL injection vulnerability. A `/admin/reset-db` endpoint is a one-request data-destruction weapon. Both are reachable by any actor with network access to the server port.

**Example (Python — vulnerable)**
```python
# AP-06: arbitrary SQL execution, no authentication
@app.route("/admin/query", methods=["POST"])
def executar_query():
    query = request.get_json().get("sql", "")
    cursor.execute(query)          # executes anything the caller sends
    ...

@app.route("/admin/reset-db", methods=["POST"])
def reset_database():              # no auth check
    cursor.execute("DELETE FROM usuarios")
    cursor.execute("DELETE FROM produtos")
    ...
```

---

## MEDIUM

---

### AP-07 · N+1 Query Pattern

**Severity:** MEDIUM

**Detection signals**
- A `for` loop (or `.forEach`) that contains a database query
- `Model.query.get(foreign_key_id)` called once per row of an outer result set
- Three nested loops each containing their own query (e.g., courses → enrollments → users → payments)
- No use of `joinedload`, `selectinload`, `JOIN`, or equivalent eager-loading mechanism
- List endpoints that fetch the full table then iterate to resolve relationships

**Why it is harmful**
For a result set of N rows with M average related rows, the query count is `1 + N` (simple case) or `1 + N + N×M` (nested). On a table with 200 tasks and 2 relationships per task, a single `GET /tasks` issues 401 queries. Response time degrades linearly or quadratically with data growth. The pattern is invisible in development with small seed data and catastrophic in production.

**Example (Python — vulnerable)**
```python
# AP-07: two extra queries per task — O(3N) total
tasks = Task.query.all()
for t in tasks:
    user = User.query.get(t.user_id)        # query N
    cat  = Category.query.get(t.category_id) # query N
```

**Example (Python — correct)**
```python
from sqlalchemy.orm import joinedload
tasks = Task.query.options(
    joinedload(Task.user),
    joinedload(Task.category)
).all()
# resolved in 1 query (or 3 with selectinload — still O(1) not O(N))
```

---

### AP-08 · Business Logic and Validation Duplicated Across Handlers

**Severity:** MEDIUM

**Detection signals**
- The same validation block (field presence checks, enum membership, numeric range guard) copy-pasted between `create_*` and `update_*` handlers
- An overdue-date calculation repeated in `get_tasks`, `get_task`, `task_stats`, `user_report`, and `summary_report`
- Magic-string lists like `['pending', 'in_progress', 'done', 'cancelled']` appearing as literals in 3+ files
- A helper module (`utils/helpers.py`) that defines constants and validation functions that are never imported

**Why it is harmful**
Divergence is inevitable. The `create` handler enforces a title length limit; the `update` handler — copy-pasted but edited — omits it. The overdue logic in the stats endpoint uses a different comparison than the one in the list endpoint. Each copy is a potential inconsistency. Fixing a rule requires finding and updating every copy, and missing one causes silent incorrect behavior.

**Example (Python — vulnerable)**
```python
# AP-08: same status enum repeated as a literal in three files
# task_routes.py line 110
if status not in ['pending', 'in_progress', 'done', 'cancelled']:

# task_routes.py line 177
if data['status'] not in ['pending', 'in_progress', 'done', 'cancelled']:

# helpers.py line 75 (defined but never imported anywhere)
valid_statuses = ['pending', 'in_progress', 'done', 'cancelled']
```

**Example (Python — correct)**
```python
# constants.py
VALID_STATUSES = ['pending', 'in_progress', 'done', 'cancelled']

# task_routes.py
from constants import VALID_STATUSES
if status not in VALID_STATUSES: ...
```

---

### AP-09 · Dead Service Layer (Defined but Never Called)

**Severity:** MEDIUM

**Detection signals**
- A `services/` directory exists with well-named classes (`NotificationService`, `PaymentService`) but no route file imports them
- Service methods have correct signatures but no call sites anywhere in the codebase
- Notification side-effects are simulated with `print()` in route handlers instead of calling the service
- `grep -r "NotificationService"` returns only the file that defines it

**Why it is harmful**
The service layer was intended to decouple business logic from HTTP handlers but was never wired in. Route handlers continue to contain inline logic (or print stubs). The service class has never run in production, so its logic is untested and likely contains bugs. The codebase signals a clean architecture that does not actually exist, misleading reviewers and new contributors.

**Example (Python — vulnerable)**
```python
# services/notification_service.py — fully implemented, never instantiated
class NotificationService:
    def notify_task_assigned(self, user, task): ...
    def notify_task_overdue(self, user, task): ...

# task_routes.py — service ignored, side-effect faked with print
db.session.commit()
print(f"ENVIANDO EMAIL: Task {task.id} criada para usuario {user_id}")  # not a real notification
```

---

## LOW

---

### AP-10 · Bare `except` Clauses Silencing All Errors

**Severity:** LOW

**Detection signals**
- `except:` with no exception type
- `except Exception as e:` where `e` is neither logged nor re-raised
- `try/except` blocks that wrap 40+ lines of logic, catching everything from `KeyError` to `DatabaseError` identically
- A 500 response returned with the message `"Erro interno"` and no server-side log entry

**Why it is harmful**
Every failure — a missing key, a type error, a database constraint violation, a network timeout — produces the same opaque response. There is no signal for on-call engineers to distinguish between a transient error and a data corruption event. During development, bugs that would be immediately obvious as tracebacks are silently swallowed, making the application appear to work while returning wrong results.

**Example (Python — vulnerable)**
```python
# AP-10: catches everything, logs nothing
@task_bp.route('/tasks', methods=['GET'])
def get_tasks():
    try:
        tasks = Task.query.all()
        for t in tasks:
            user = User.query.get(t.user_id)  # KeyError? AttributeError? Silent.
            ...
    except:                                    # bare except — catches SystemExit too
        return jsonify({'error': 'Erro interno'}), 500
```

**Example (Python — correct)**
```python
except Exception:
    app.logger.exception("Unhandled error in get_tasks")
    return jsonify({'error': 'Erro interno'}), 500
```

---

### AP-11 · `print()` Used for Logging and Notification Simulation

**Severity:** LOW

**Detection signals**
- `print("ENVIANDO EMAIL: ...")`, `print("NOTIFICAÇÃO: ...")`, `print("ENVIANDO SMS: ...")`
- `console.log(...)` used for error reporting in production paths
- Operational events (user created, order placed, payment approved) written only to stdout with no log level, timestamp, or correlation ID
- `print("ERRO: " + str(e))` as the sole error-handling action

**Why it is harmful**
`print()` output goes to stdout with no structured metadata. It cannot be filtered by level, routed to a log aggregator, correlated to a request ID, or rate-limited. In container environments stdout may be dropped entirely. Notification stubs create the impression that emails or SMS messages are being sent when they are not, hiding missing integrations from code reviewers.

**Example (Python — vulnerable)**
```python
# AP-11: notifications simulated as print, errors logged as print
print("ENVIANDO EMAIL: Pedido " + str(pedido_id) + " criado")
print("ENVIANDO SMS: Seu pedido foi recebido!")
print("ERRO ao criar produto: " + str(e))
```

**Example (Python — correct)**
```python
import logging
logger = logging.getLogger(__name__)

logger.info("Order %s created for user %s", pedido_id, usuario_id)
notification_service.notify_order_created(user, order)   # real call, not a stub
logger.exception("Failed to create product")             # includes full traceback
```

---

### AP-12 · Deprecated API Usage

**Severity:** LOW (escalates to MEDIUM if the deprecated call raises warnings in the current runtime version)

**Detection signals**
- `User.query.get(id)` — deprecated in SQLAlchemy 2.0; replaced by `db.session.get(User, id)`
- `db.session.execute(text(...))` without the `text()` wrapper in SQLAlchemy 2.x
- `datetime.utcnow()` — deprecated in Python 3.12; replaced by `datetime.now(timezone.utc)`
- Express `req.param()` — removed in Express 5; replaced by `req.params.<name>`
- `app.use(express.bodyParser())` — removed; replaced by `express.json()` and `express.urlencoded()`
- Flask `@app.before_first_request` — removed in Flask 2.3; replaced by `with app.app_context()`
- SQLAlchemy `Query.get()` called anywhere in a Flask-SQLAlchemy 3.x project

**Why it is harmful**
Deprecated calls emit warnings that pollute logs and obscure real errors. They are removed in the next major version, meaning a routine dependency upgrade silently breaks the application. Some deprecated patterns (like `utcnow()`) produce timezone-naive datetimes that cause incorrect comparisons when mixed with timezone-aware values from external sources.

**Example (Python — vulnerable)**
```python
# AP-12a: deprecated in SQLAlchemy 2.0
task = Task.query.get(task_id)
user = User.query.get(user_id)

# AP-12b: deprecated in Python 3.12
created_at = db.Column(db.DateTime, default=datetime.utcnow)
if task.due_date < datetime.utcnow():
```

**Example (Python — correct)**
```python
# AP-12a: current SQLAlchemy 2.x style
task = db.session.get(Task, task_id)
user = db.session.get(User, user_id)

# AP-12b: timezone-aware, not deprecated
from datetime import datetime, timezone
created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
if task.due_date < datetime.now(timezone.utc):
```

---

## Quick-reference index

| ID | Name | Severity |
|---|---|---|
| AP-01 | SQL Injection via String Concatenation | CRITICAL |
| AP-02 | Reversible or Broken Password Storage | CRITICAL |
| AP-03 | Hardcoded Secrets in Source Code | CRITICAL |
| AP-04 | God Class / God Module | HIGH |
| AP-05 | Fake or Trivially Forgeable Authentication | HIGH |
| AP-06 | Unauthenticated Destructive or Administrative Endpoints | HIGH |
| AP-07 | N+1 Query Pattern | MEDIUM |
| AP-08 | Business Logic and Validation Duplicated Across Handlers | MEDIUM |
| AP-09 | Dead Service Layer (Defined but Never Called) | MEDIUM |
| AP-10 | Bare `except` Clauses Silencing All Errors | LOW |
| AP-11 | `print()` Used for Logging and Notification Simulation | LOW |
| AP-12 | Deprecated API Usage | LOW |

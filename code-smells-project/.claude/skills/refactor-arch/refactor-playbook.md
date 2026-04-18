# Refactor Playbook

Transformation patterns for the `refactor-arch` skill.
Each pattern maps one or more anti-patterns from `anti-pattern-catalog.md` to a concrete, step-by-step refactoring toward clean MVC.

Patterns are ordered from highest-impact to lowest. Apply them in the sequence listed when doing a full migration.

---

## RP-01 · Extract Configuration to Environment Variables

**Anti-pattern addressed:** AP-03 (Hardcoded Secrets in Source Code)

**Refactor goal:**
Remove every credential, secret, and environment-specific value from source code. All configuration is loaded from environment variables at startup. The application fails fast and loudly if a required variable is missing.

**Transformation steps**

1. Search all source files for string literals assigned to variables containing: `key`, `secret`, `pass`, `password`, `token`, `host`, `port`, `uri`, `url`, `user`, `smtp`.
2. Create `config.py` (Python) or `config.js` (Node) in the project root.
3. For each literal found, replace it with an `os.environ` / `process.env` read. Use a default of `None` for secrets (force explicit setting) and a safe default for non-sensitive values like port numbers.
4. Add a startup guard: if any required variable is `None`, raise a `RuntimeError` with a clear message before the server binds.
5. Create `.env.example` listing every variable name with a placeholder value and a comment explaining what it is.
6. Verify `.env` is in `.gitignore`. Add it if absent.
7. Update every file that previously imported the hardcoded value to import from `config` instead.
8. Delete the original literals.

**Before (Python)**
```python
# app.py — secrets hardcoded
app.config['SECRET_KEY'] = 'minha-chave-super-secreta-123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tasks.db'

# utils.js — production credentials in source
const config = {
    dbPass: 'senha_super_secreta_prod_123',
    paymentGatewayKey: 'pk_live_1234567890abcdef',
    smtpUser: 'no-reply@fullcycle.com.br',
    port: 3000
};
```

**After (Python)**
```python
# config.py
import os

def _require(name):
    value = os.environ.get(name)
    if value is None:
        raise RuntimeError(f"Required environment variable '{name}' is not set.")
    return value

SECRET_KEY          = _require('SECRET_KEY')
DATABASE_URI        = os.environ.get('DATABASE_URI', 'sqlite:///tasks.db')
PAYMENT_GATEWAY_KEY = _require('PAYMENT_GATEWAY_KEY')
SMTP_USER           = _require('SMTP_USER')
SMTP_PASSWORD       = _require('SMTP_PASSWORD')
PORT                = int(os.environ.get('PORT', 5000))

# app.py
from config import SECRET_KEY, DATABASE_URI
app.config['SECRET_KEY'] = SECRET_KEY
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URI
```

```
# .env.example
SECRET_KEY=change-me-to-a-random-64-char-string
DATABASE_URI=sqlite:///tasks.db
PAYMENT_GATEWAY_KEY=pk_live_...
SMTP_USER=no-reply@example.com
SMTP_PASSWORD=
PORT=5000
```

---

## RP-02 · Replace String-Concatenated SQL with Parameterized Queries

**Anti-pattern addressed:** AP-01 (SQL Injection via String Concatenation)

**Refactor goal:**
Eliminate every instance of user-controlled data embedded in a SQL string. All values are passed as parameters through the database driver's placeholder mechanism.

**Transformation steps**

1. Search for `cursor.execute(` followed by a string that contains `+`, `%`, `.format(`, or `f"`. Each hit is a candidate.
2. For each query, extract the variable parts into a separate tuple or list.
3. Replace the concatenated string with a parameterized template using `?` (sqlite3, most drivers) or `%s` (psycopg2, mysqlclient).
4. Pass the parameter tuple as the second argument to `cursor.execute()`.
5. For dynamically constructed `WHERE` clauses (filter functions), build the clause with fixed placeholder strings and accumulate the parameter values in a list — never the values themselves in the string.
6. Re-run the application and verify existing test coverage still passes. If no tests exist, manually test each modified endpoint.

**Before**
```python
# Multiple SQL injection points across models.py

# Simple lookup — injectable via ?id=1 OR 1=1
cursor.execute("SELECT * FROM produtos WHERE id = " + str(id))

# Insert — all five fields injectable
cursor.execute(
    "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES ('" +
    nome + "', '" + descricao + "', " + str(preco) + ", " + str(estoque) + ", '" + categoria + "')"
)

# Dynamic search — four independent injection points
query = "SELECT * FROM produtos WHERE 1=1"
if termo:
    query += " AND (nome LIKE '%" + termo + "%' OR descricao LIKE '%" + termo + "%')"
if categoria:
    query += " AND categoria = '" + categoria + "'"
cursor.execute(query)
```

**After**
```python
# Parameterized — no user data ever touches the SQL string

cursor.execute("SELECT * FROM produtos WHERE id = ?", (id,))

cursor.execute(
    "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
    (nome, descricao, preco, estoque, categoria)
)

# Dynamic WHERE built from fixed fragments; values accumulated separately
conditions = []
params = []
if termo:
    conditions.append("(nome LIKE ? OR descricao LIKE ?)")
    params.extend([f"%{termo}%", f"%{termo}%"])
if categoria:
    conditions.append("categoria = ?")
    params.append(categoria)

where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
cursor.execute(f"SELECT * FROM produtos {where}", params)
```

---

## RP-03 · Replace Broken Hashing with bcrypt

**Anti-pattern addressed:** AP-02 (Reversible or Broken Password Storage)

**Refactor goal:**
Store passwords using a modern adaptive hashing algorithm (bcrypt) with a per-user salt. Remove password hashes from all API responses.

**Transformation steps**

1. Add the hashing library to the dependency file:
   - Python: `flask-bcrypt` → `requirements.txt`
   - Node: `bcryptjs` → `package.json`
2. Initialize the library in the app factory and inject or import it in the model.
3. In the `User` model, replace the `set_password` body with a bcrypt hash call (cost factor ≥ 12).
4. Replace the `check_password` body with a bcrypt verify call.
5. Audit every `to_dict()` / serialization method on the `User` model. Remove the `password` field. Create a `to_public_dict()` method that explicitly lists only safe fields.
6. Replace every call site that uses `user.to_dict()` in a response with `user.to_public_dict()`.
7. Note: existing password hashes stored in the database are now invalid. Add a migration note or force a password reset flow if the application has real users.

**Before**
```python
# models/user.py
import hashlib

def set_password(self, pwd):
    self.password = hashlib.md5(pwd.encode()).hexdigest()   # broken

def check_password(self, pwd):
    return self.password == hashlib.md5(pwd.encode()).hexdigest()

def to_dict(self):
    return {
        'id': self.id,
        'name': self.name,
        'email': self.email,
        'password': self.password,   # hash leaked in every response
        ...
    }

# routes/user_routes.py
return jsonify(user.to_dict()), 201   # sends password hash to caller
```

**After**
```python
# models/user.py
from flask_bcrypt import Bcrypt
bcrypt = Bcrypt()

def set_password(self, pwd):
    self.password = bcrypt.generate_password_hash(pwd, rounds=12).decode('utf-8')

def check_password(self, pwd):
    return bcrypt.check_password_hash(self.password, pwd)

def to_public_dict(self):
    return {                          # password field is absent by design
        'id': self.id,
        'name': self.name,
        'email': self.email,
        'role': self.role,
        'active': self.active,
        'created_at': str(self.created_at)
    }

# routes/user_routes.py
return jsonify(user.to_public_dict()), 201
```

---

## RP-04 · Decompose a God Class into Layered MVC Modules

**Anti-pattern addressed:** AP-04 (God Class / God Module)

**Refactor goal:**
Break a single class or module that owns all responsibilities into discrete layers: models, repositories, services, controllers, and route registration. Each layer imports only from the layer directly below it.

**Transformation steps**

1. List every distinct responsibility in the God class (DB init, route registration, payment logic, enrollment, reporting, user creation, audit logging).
2. Create the target directory structure:
   ```
   models/           one file per domain entity
   repositories/     one file per entity — all DB access
   services/         one file per domain area — business logic
   controllers/      one file per domain — thin HTTP handlers
   routes/           one file per domain — URL registration only
   ```
3. Move database schema creation and seeding to a `database.py` module called from the app entry point.
4. For each entity, create a repository file. Move every database query that touches that entity into a function in its repository. Repository functions take plain values, return model instances or dicts.
5. For each business workflow (checkout, enrollment, reporting), create a service function. The service calls repository functions and contains all domain decisions. Services must not import Flask/Express request or response objects.
6. For each route group, create a controller file. Controller functions: extract data from `request`, call one service function, return a JSON response. Maximum 15 lines per controller function.
7. For each route group, create a route file. Route files contain only `Blueprint`/`Router` declarations and `app.add_url_rule` / `router.get(...)` calls.
8. Delete the God class file once all responsibilities have been moved.

**Before**
```js
// AppManager.js — 142 lines, owns everything
class AppManager {
    constructor() {
        this.db = new sqlite3.Database(':memory:');   // DB connection
    }
    initDb() {
        this.db.run("CREATE TABLE users ...");        // schema + seed
        this.db.run("INSERT INTO users ...");
    }
    setupRoutes(app) {
        app.post('/api/checkout', (req, res) => {
            // validates input, looks up course, creates user,
            // processes payment, inserts enrollment, writes audit log
            // — all in one 50-line nested callback chain
        });
        app.get('/api/admin/financial-report', (req, res) => {
            // nested forEach loops with manual async counters
        });
        app.delete('/api/users/:id', (req, res) => { ... });
    }
}
```

**After**
```
database.js                  — connect(), createSchema(), seed()
models/User.js               — field definitions only
models/Course.js
repositories/userRepo.js     — findByEmail(), create(), deleteById()
repositories/courseRepo.js   — findActiveById()
repositories/enrollmentRepo.js
services/checkoutService.js  — processCheckout(dto) — orchestrates repos
services/reportService.js    — getFinancialReport()
controllers/checkoutCtrl.js  — extracts req.body, calls checkoutService, returns res.json
controllers/reportCtrl.js
routes/checkout.js           — router.post('/api/checkout', checkoutCtrl.checkout)
routes/report.js
app.js                       — mounts routers, starts server
```

```js
// services/checkoutService.js — no req/res, pure domain logic
async function processCheckout({ userName, email, password, courseId, cardNumber }) {
    const course = await courseRepo.findActiveById(courseId);
    if (!course) throw new NotFoundError('Course not found');

    const paymentStatus = cardNumber.startsWith('4') ? 'PAID' : 'DENIED';
    if (paymentStatus === 'DENIED') throw new PaymentDeniedError();

    let user = await userRepo.findByEmail(email);
    if (!user) user = await userRepo.create({ name: userName, email, password });

    const enrollment = await enrollmentRepo.create({ userId: user.id, courseId });
    await paymentRepo.create({ enrollmentId: enrollment.id, amount: course.price, status: paymentStatus });
    return { enrollmentId: enrollment.id };
}

// controllers/checkoutCtrl.js — thin, no logic
async function checkout(req, res) {
    try {
        const result = await checkoutService.processCheckout({
            userName: req.body.usr, email: req.body.eml,
            password: req.body.pwd, courseId: req.body.c_id, cardNumber: req.body.card
        });
        res.status(200).json({ msg: 'Sucesso', enrollment_id: result.enrollmentId });
    } catch (err) {
        if (err instanceof NotFoundError)     return res.status(404).send(err.message);
        if (err instanceof PaymentDeniedError) return res.status(400).send('Pagamento recusado');
        res.status(500).send('Erro interno');
    }
}
```

---

## RP-05 · Eliminate N+1 Queries with Eager Loading or Aggregate SQL

**Anti-pattern addressed:** AP-07 (N+1 Query Pattern)

**Refactor goal:**
Replace per-row queries inside loops with either ORM eager loading (for relationship resolution) or a single aggregate SQL query (for reporting). Reduce query count from O(N) or O(N×M) to O(1) or O(number of distinct aggregations).

**Transformation steps**

1. Identify every `for` loop that contains a database call. Count the relationships being resolved per row.
2. For relationship resolution (fetching a related model per row): add `joinedload` or `selectinload` to the outer query. Remove the inner queries entirely.
3. For aggregate reporting (counting, summing per group): replace the loop with a single SQL `GROUP BY` query using SQLAlchemy's `func` or a raw aggregate query.
4. Add pagination to all unbounded list queries: accept `page` and `per_page` query parameters, default to `per_page=50`.
5. Verify the response shape is identical before and after the change.

**Before**
```python
# task_routes.py — 1 + 2N queries for N tasks
tasks = Task.query.all()           # query 1
for t in tasks:
    user = User.query.get(t.user_id)          # query N
    cat  = Category.query.get(t.category_id)  # query N
    task_data['user_name'] = user.name if user else None
    task_data['category_name'] = cat.name if cat else None

# report_routes.py — 1 + U + U×T queries (U users, T tasks per user)
users = User.query.all()
for u in users:
    user_tasks = Task.query.filter_by(user_id=u.id).all()   # query per user
    completed = sum(1 for t in user_tasks if t.status == 'done')
```

**After**
```python
# task_routes.py — 1 query (or 3 with selectinload, still O(1))
from sqlalchemy.orm import joinedload

tasks = (
    Task.query
    .options(joinedload(Task.user), joinedload(Task.category))
    .paginate(page=page, per_page=per_page, error_out=False)
)
for t in tasks.items:
    task_data['user_name']     = t.user.name if t.user else None
    task_data['category_name'] = t.category.name if t.category else None

# report_routes.py — single aggregate query replaces the nested loop
from sqlalchemy import func

user_stats = (
    db.session.query(
        User.id,
        User.name,
        func.count(Task.id).label('total'),
        func.sum(db.case((Task.status == 'done', 1), else_=0)).label('completed')
    )
    .outerjoin(Task, Task.user_id == User.id)
    .group_by(User.id)
    .all()
)
```

---

## RP-06 · Consolidate Duplicated Business Rules into a Single Source of Truth

**Anti-pattern addressed:** AP-08 (Business Logic and Validation Duplicated Across Handlers)

**Refactor goal:**
Every business rule — status enumerations, priority bounds, overdue logic, discount thresholds — exists in exactly one place. All code that needs that rule imports it from that place.

**Transformation steps**

1. Search all source files for the same literal repeated 3+ times (e.g., `['pending', 'in_progress', 'done', 'cancelled']`). List every occurrence and its file.
2. Create `constants.py` (Python) or `constants.js` (Node) at the project root (or inside a `config/` directory). Define each repeated value as a named constant.
3. For complex rules (overdue calculation, discount tiers), identify the model or service that is the most appropriate owner. Add or clean up the method there (`Task.is_overdue()`, `PricingService.calculate_discount()`).
4. Replace every inline copy of the rule with an import of the constant or a call to the canonical method.
5. Delete helper files that defined these rules but were never imported (they are now superseded).
6. Run a search for the old literal to confirm zero remaining occurrences.

**Before**
```python
# task_routes.py line 110 — status list as literal
if status not in ['pending', 'in_progress', 'done', 'cancelled']:

# task_routes.py line 177 — same literal, same file
if data['status'] not in ['pending', 'in_progress', 'done', 'cancelled']:

# report_routes.py line 19 — same literal, different file
pending = Task.query.filter_by(status='pending').count()

# helpers.py line 75 — defined but never imported
valid_statuses = ['pending', 'in_progress', 'done', 'cancelled']

# Overdue logic duplicated in 5 locations across 3 files:
if t.due_date and t.due_date < datetime.utcnow():
    if t.status != 'done' and t.status != 'cancelled':
        task_data['overdue'] = True
```

**After**
```python
# constants.py
VALID_STATUSES   = ['pending', 'in_progress', 'done', 'cancelled']
VALID_PRIORITIES = range(1, 6)           # 1–5 inclusive
VALID_ROLES      = ['user', 'admin', 'manager']
MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 200
MIN_PASSWORD_LENGTH = 8

# models/task.py — single canonical overdue check, already exists, now actually used
def is_overdue(self):
    if self.due_date and self.status not in ('done', 'cancelled'):
        return self.due_date < datetime.now(timezone.utc)
    return False

# task_routes.py — all duplicates replaced
from constants import VALID_STATUSES
if status not in VALID_STATUSES: ...

# any route or report that needs overdue
task_data['overdue'] = t.is_overdue()   # one call, zero duplication
```

---

## RP-07 · Wire a Dead Service Layer and Remove print() Stubs

**Anti-pattern addressed:** AP-09 (Dead Service Layer), AP-11 (print() for Logging)

**Refactor goal:**
Instantiate and inject service classes that were defined but never used. Replace every `print("ENVIANDO EMAIL: ...")` and `print("NOTIFICAÇÃO: ...")` stub with a real call to the service method. Replace all remaining `print()` logging with structured logger calls.

**Transformation steps**

1. Identify every service class in `services/` that has zero import references outside its own file.
2. For each such service, identify the route handler that contains the `print()` stub that was meant to be replaced by the service.
3. Instantiate the service in the app factory or as a module-level singleton in its file.
4. In each route handler (or better: in the corresponding service/controller), replace the `print()` stub with the actual service method call.
5. If the service requires credentials (SMTP host/password), ensure those are now loaded from config (RP-01 must be applied first).
6. Replace all remaining `print()` calls used for logging with `logger = logging.getLogger(__name__)` and appropriate level calls (`logger.info`, `logger.warning`, `logger.exception`).
7. Configure the root logger in `app.py` with a format that includes timestamp, level, and module name.

**Before**
```python
# services/notification_service.py — defined, never called
class NotificationService:
    def __init__(self):
        self.email_user     = 'taskmanager@gmail.com'   # hardcoded
        self.email_password = 'senha123'                 # hardcoded

    def notify_task_assigned(self, user, task): ...
    def notify_task_overdue(self, user, task):  ...

# task_routes.py — service ignored, side-effect faked with print
db.session.commit()
print(f"Task criada: {task.id} - {task.title}")          # not a log
print(f"ENVIANDO EMAIL: Pedido {pedido_id} criado")      # not a notification
print(f"ENVIANDO SMS: Seu pedido foi recebido!")
print(f"ERRO ao criar produto: {str(e)}")                # not error logging
```

**After**
```python
# services/notification_service.py — credentials from config
import logging
from config import SMTP_USER, SMTP_PASSWORD

logger = logging.getLogger(__name__)

class NotificationService:
    def __init__(self):
        self.email_user     = SMTP_USER
        self.email_password = SMTP_PASSWORD

    def notify_task_assigned(self, user, task):
        subject = f"Nova task atribuída: {task.title}"
        body    = f"Olá {user.name}, a task '{task.title}' foi atribuída a você."
        sent = self.send_email(user.email, subject, body)
        if sent:
            logger.info("Assignment notification sent to %s for task %s", user.email, task.id)

# app.py — instantiate once
from services.notification_service import NotificationService
notification_service = NotificationService()

# task_routes.py / task service — real call, structured logging
import logging
logger = logging.getLogger(__name__)

db.session.commit()
logger.info("Task created: id=%s title=%r", task.id, task.title)

if task.user_id:
    notification_service.notify_task_assigned(task.user, task)

# error path
except Exception:
    db.session.rollback()
    logger.exception("Failed to create task")
    return jsonify({'error': 'Erro ao criar task'}), 500
```

---

## RP-08 · Replace Bare `except` with Typed Handlers and Structured Logging

**Anti-pattern addressed:** AP-10 (Bare `except` Clauses Silencing All Errors)

**Refactor goal:**
Every exception handler catches a specific exception type, logs the full traceback, and returns an appropriate HTTP status code. No exception is silently discarded.

**Transformation steps**

1. Search for `except:` (bare) and `except Exception` with no logging. List every occurrence.
2. For each handler, identify what the `try` block is actually doing: ORM query, external HTTP call, date parsing, JSON decode. Determine the specific exceptions that can legitimately occur.
3. Replace `except:` with the most specific type(s) appropriate. Common cases:
   - Date parse: `except ValueError`
   - DB constraint: `except sqlalchemy.exc.IntegrityError`
   - Missing JSON field: `except KeyError`
   - Generic fallback: `except Exception` — acceptable only as a final catch-all, never as the only handler
4. In every `except` block, add `logger.exception("context message")` before the return statement.
5. For `try` blocks that span 30+ lines: shrink the `try` scope to only the lines that can raise. Validation logic outside the DB call does not need to be inside the `try`.
6. Register a global error handler in `app.py` for unhandled exceptions to avoid leaking tracebacks to clients.

**Before**
```python
# task_routes.py — four separate bare excepts, no logging

@task_bp.route('/tasks', methods=['GET'])
def get_tasks():
    try:
        tasks = Task.query.all()
        for t in tasks:
            ...                            # any error anywhere is caught below
    except:                                # catches KeyboardInterrupt, SystemExit, everything
        return jsonify({'error': 'Erro interno'}), 500

@task_bp.route('/tasks', methods=['POST'])
def create_task():
    ...
    try:
        task.due_date = datetime.strptime(due_date, '%Y-%m-%d')
    except:                                # silently eats ValueError AND any other error
        return jsonify({'error': 'Formato de data inválido'}), 400

    try:
        db.session.add(task)
        db.session.commit()
    except Exception as e:                 # e is never logged
        db.session.rollback()
        return jsonify({'error': 'Erro ao criar task'}), 500
```

**After**
```python
import logging
from sqlalchemy.exc import IntegrityError, OperationalError

logger = logging.getLogger(__name__)

@task_bp.route('/tasks', methods=['GET'])
def get_tasks():
    # No try/except needed here — ORM errors propagate to the global handler
    tasks = Task.query.options(joinedload(Task.user), joinedload(Task.category)).all()
    return jsonify([t.to_public_dict() for t in tasks]), 200

@task_bp.route('/tasks', methods=['POST'])
def create_task():
    data = request.get_json()
    processed, error = process_task_data(data)   # validation in helper, not in try
    if error:
        return jsonify({'error': error}), 400

    task = Task(**processed)
    try:
        db.session.add(task)
        db.session.commit()                       # only the DB call is in try
    except IntegrityError:
        db.session.rollback()
        logger.warning("Integrity error creating task: %r", processed)
        return jsonify({'error': 'Dados duplicados ou inválidos'}), 409
    except OperationalError:
        db.session.rollback()
        logger.exception("DB operational error creating task")
        return jsonify({'error': 'Erro de banco de dados'}), 500

    logger.info("Task created: id=%s", task.id)
    return jsonify(task.to_public_dict()), 201

# app.py — global fallback so no traceback ever reaches the client
@app.errorhandler(Exception)
def handle_unexpected(err):
    logger.exception("Unhandled exception")
    return jsonify({'error': 'Erro interno do servidor'}), 500
```

---

## RP-09 · Migrate Deprecated API Calls to Current Equivalents

**Anti-pattern addressed:** AP-12 (Deprecated API Usage)

**Refactor goal:**
Replace all calls to removed or deprecated framework and standard-library APIs with their current equivalents. Eliminate deprecation warnings from logs so real warnings remain visible.

**Transformation steps**

1. Run the application with warnings enabled (`python -W all app.py` or `NODE_OPTIONS=--trace-deprecation node app.js`). Capture all `DeprecationWarning` lines.
2. For each warning, identify the call site in source code.
3. Apply the specific replacement listed below.
4. Re-run with warnings enabled and confirm no deprecation warnings remain.

**Replacement table**

| Deprecated call | Current replacement | Version where deprecated |
|---|---|---|
| `Model.query.get(id)` | `db.session.get(Model, id)` | SQLAlchemy 2.0 |
| `datetime.utcnow()` | `datetime.now(timezone.utc)` | Python 3.12 |
| `datetime.utcnow` as column default | `lambda: datetime.now(timezone.utc)` | Python 3.12 |
| `@app.before_first_request` | `with app.app_context(): ...` in module body | Flask 2.3 |
| `flask.escape()` | `markupsafe.escape()` | Flask 2.0 |
| `req.param('name')` | `req.params.name` | Express 5 |
| `express.bodyParser()` | `express.json()` + `express.urlencoded()` | Express 4 |
| `res.json(obj, status)` | `res.status(status).json(obj)` | Express 4 |

**Before**
```python
# models/task.py — two deprecated calls
from datetime import datetime

class Task(db.Model):
    created_at = db.Column(db.DateTime, default=datetime.utcnow)      # DeprecationWarning in 3.12
    updated_at = db.Column(db.DateTime, default=datetime.utcnow,
                           onupdate=datetime.utcnow)

    def is_overdue(self):
        if self.due_date < datetime.utcnow():                         # naive datetime comparison
            ...

# task_routes.py — deprecated ORM lookup
task = Task.query.get(task_id)   # LegacyAPIWarning in SQLAlchemy 2.x
user = User.query.get(user_id)
```

**After**
```python
# models/task.py
from datetime import datetime, timezone

def _now():
    return datetime.now(timezone.utc)

class Task(db.Model):
    created_at = db.Column(db.DateTime, default=_now)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now)

    def is_overdue(self):
        if self.due_date and self.status not in ('done', 'cancelled'):
            due = self.due_date.replace(tzinfo=timezone.utc) if self.due_date.tzinfo is None else self.due_date
            return due < datetime.now(timezone.utc)
        return False

# task_routes.py
task = db.session.get(Task, task_id)   # current SQLAlchemy 2.x style
user = db.session.get(User, user_id)
```

---

## RP-10 · Relocate Misplaced Endpoints and Enforce One-Blueprint-Per-Domain

**Anti-pattern addressed:** AP-08 (logic in wrong module), AP-04 (structural disorder)

**Refactor goal:**
Each domain entity has exactly one route file (Blueprint / Router). No route file contains endpoints for a different domain. Route files contain only URL registration — no business logic, no queries, no validation.

**Transformation steps**

1. List all route files and all endpoints registered within each. Flag every endpoint whose entity does not match the file name (e.g., `/categories` endpoints inside `report_routes.py`).
2. For each misplaced endpoint group, create the correct route file if it does not exist (e.g., `routes/category_routes.py`).
3. Move the handler functions to their correct controller file (e.g., `controllers/category_controller.py`).
4. Register the new Blueprint in `app.py`.
5. Remove the misplaced registrations from the original file.
6. Verify the original Blueprint no longer registers any endpoint outside its domain.
7. Confirm all routes still respond at the same method + path using the snapshot taken in Phase 3 pre-flight.

**Before**
```python
# report_routes.py — reports blueprint also owns all category CRUD
report_bp = Blueprint('reports', __name__)

@report_bp.route('/reports/summary', methods=['GET'])
def summary_report(): ...

@report_bp.route('/reports/user/<int:user_id>', methods=['GET'])
def user_report(user_id): ...

# ↓ these three have nothing to do with reports
@report_bp.route('/categories', methods=['GET'])
def get_categories(): ...

@report_bp.route('/categories', methods=['POST'])
def create_category(): ...

@report_bp.route('/categories/<int:cat_id>', methods=['PUT'])
def update_category(cat_id): ...

@report_bp.route('/categories/<int:cat_id>', methods=['DELETE'])
def delete_category(cat_id): ...
```

**After**
```python
# routes/report_routes.py — reports only
from controllers.report_controller import summary_report, user_report

report_bp = Blueprint('reports', __name__)
report_bp.add_url_rule('/reports/summary',           view_func=summary_report,  methods=['GET'])
report_bp.add_url_rule('/reports/user/<int:user_id>', view_func=user_report,    methods=['GET'])

# routes/category_routes.py — new file, categories only
from controllers.category_controller import (
    list_categories, create_category, update_category, delete_category
)

category_bp = Blueprint('categories', __name__)
category_bp.add_url_rule('/categories',              view_func=list_categories,  methods=['GET'])
category_bp.add_url_rule('/categories',              view_func=create_category,  methods=['POST'])
category_bp.add_url_rule('/categories/<int:cat_id>', view_func=update_category,  methods=['PUT'])
category_bp.add_url_rule('/categories/<int:cat_id>', view_func=delete_category,  methods=['DELETE'])

# app.py — register both
from routes.report_routes   import report_bp
from routes.category_routes import category_bp
app.register_blueprint(report_bp)
app.register_blueprint(category_bp)
```

---

## Quick-reference index

| ID | Name | Anti-patterns addressed |
|---|---|---|
| RP-01 | Extract Configuration to Environment Variables | AP-03 |
| RP-02 | Replace String-Concatenated SQL with Parameterized Queries | AP-01 |
| RP-03 | Replace Broken Hashing with bcrypt | AP-02 |
| RP-04 | Decompose a God Class into Layered MVC Modules | AP-04 |
| RP-05 | Eliminate N+1 Queries with Eager Loading or Aggregate SQL | AP-07 |
| RP-06 | Consolidate Duplicated Business Rules into a Single Source of Truth | AP-08 |
| RP-07 | Wire a Dead Service Layer and Remove print() Stubs | AP-09, AP-11 |
| RP-08 | Replace Bare `except` with Typed Handlers and Structured Logging | AP-10 |
| RP-09 | Migrate Deprecated API Calls to Current Equivalents | AP-12 |
| RP-10 | Relocate Misplaced Endpoints and Enforce One-Blueprint-Per-Domain | AP-04, AP-08 |

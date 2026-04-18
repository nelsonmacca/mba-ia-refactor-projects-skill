"""
Smoke test for the refactored API using Flask's test client.
Run with: SECRET_KEY=test python validate.py
"""
import os
import sys
import tempfile

# Must be set before importing config/app
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-validation-only")
os.environ["DATABASE_PATH"] = tempfile.mktemp(suffix="_validate.db")

from app import app  # noqa: E402 — env must be set first

client = app.test_client()

results = []
token = None


def check(method, path, expected, data=None, use_auth=False, label=None):
    label = label or f"{method} {path}"
    headers = {}
    if use_auth and token:
        headers["Authorization"] = f"Bearer {token}"
    kwargs = {"headers": headers}
    if data is not None:
        kwargs["json"] = data
    resp = getattr(client, method.lower())(path, **kwargs)
    ok = resp.status_code == expected
    mark = "OK " if ok else "FAIL"
    results.append((mark, label, resp.status_code, expected))
    if not ok:
        try:
            body = resp.get_json()
        except Exception:
            body = resp.data
        print(f"  [FAIL] {label}: got {resp.status_code}, want {expected} — {body}")
    return resp


# ── Index ────────────────────────────────────────────────────────────────────
check("GET", "/", 200, label="GET /")
check("GET", "/health", 200, label="GET /health")

# ── Produtos ─────────────────────────────────────────────────────────────────
check("GET", "/produtos", 200, label="GET /produtos")
check("GET", "/produtos/busca", 200, label="GET /produtos/busca")
check("GET", "/produtos/busca?q=mouse", 200, label="GET /produtos/busca?q=mouse")
check("GET", "/produtos/1", 200, label="GET /produtos/1")
check("GET", "/produtos/9999", 404, label="GET /produtos/9999 (not found)")

r = check("POST", "/produtos", 201,
          data={"nome": "Produto Teste", "preco": 99.9, "estoque": 5, "categoria": "geral"},
          label="POST /produtos")
new_id = r.get_json()["dados"]["id"]

check("PUT", f"/produtos/{new_id}", 200,
      data={"nome": "Produto Atualizado", "preco": 109.9, "estoque": 3, "categoria": "geral"},
      label=f"PUT /produtos/{new_id}")

# DELETE requires auth — should get 401 without token
check("DELETE", f"/produtos/{new_id}", 401, label=f"DELETE /produtos/{new_id} (no auth -> 401)")

# ── Usuários ─────────────────────────────────────────────────────────────────
check("GET", "/usuarios", 200, label="GET /usuarios")
check("GET", "/usuarios/1", 200, label="GET /usuarios/1")
check("GET", "/usuarios/9999", 404, label="GET /usuarios/9999 (not found)")
check("POST", "/usuarios", 201,
      data={"nome": "Teste User", "email": "teste@smoke.com", "senha": "pass123"},
      label="POST /usuarios")

# ── Login ─────────────────────────────────────────────────────────────────────
r = check("POST", "/login", 200,
          data={"email": "admin@loja.com", "senha": "admin123"},
          label="POST /login (admin)")
token = r.get_json()["dados"]["token"]

check("POST", "/login", 401,
      data={"email": "admin@loja.com", "senha": "errada"},
      label="POST /login (wrong password -> 401)")

# ── Pedidos ───────────────────────────────────────────────────────────────────
check("GET", "/pedidos", 200, label="GET /pedidos")
check("GET", "/pedidos/usuario/1", 200, label="GET /pedidos/usuario/1")

# POST /pedidos requires auth
check("POST", "/pedidos", 401,
      data={"usuario_id": 1, "itens": [{"produto_id": 1, "quantidade": 1}]},
      label="POST /pedidos (no auth -> 401)")

r = check("POST", "/pedidos", 201,
          data={"usuario_id": 1, "itens": [{"produto_id": 2, "quantidade": 1}]},
          use_auth=True, label="POST /pedidos (with auth)")
pedido_id = r.get_json()["dados"]["pedido_id"]

# PUT status requires auth
check("PUT", f"/pedidos/{pedido_id}/status", 401,
      data={"status": "aprovado"},
      label=f"PUT /pedidos/{pedido_id}/status (no auth -> 401)")

check("PUT", f"/pedidos/{pedido_id}/status", 200,
      data={"status": "aprovado"},
      use_auth=True, label=f"PUT /pedidos/{pedido_id}/status (with auth)")

check("PUT", f"/pedidos/{pedido_id}/status", 400,
      data={"status": "invalido"},
      use_auth=True, label=f"PUT /pedidos/{pedido_id}/status (bad status -> 400)")

# ── Relatórios ────────────────────────────────────────────────────────────────
check("GET", "/relatorios/vendas", 200, label="GET /relatorios/vendas")

# ── Confirm CRITICAL admin endpoints are gone ─────────────────────────────────
check("POST", "/admin/reset-db", 404, label="POST /admin/reset-db (removed -> 404)")
check("POST", "/admin/query", 404, label="POST /admin/query (removed -> 404)")

# ── Summary ───────────────────────────────────────────────────────────────────
passed = sum(1 for r in results if r[0] == "OK ")
total = len(results)
print()
print("=" * 60)
print(f"SMOKE TEST RESULTS: {passed}/{total} passed")
print("=" * 60)
for mark, label, got, want in results:
    print(f"  [{mark}] {label}")

if passed < total:
    sys.exit(1)

import logging
from database import get_db

logger = logging.getLogger(__name__)


def criar(usuario_id, itens_validados, total):
    """
    Inserts the order and all items in a single transaction.
    itens_validados: list of {produto_id, quantidade, preco_unitario}.
    Rolls back and re-raises on any error.
    """
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
            (usuario_id, total),
        )
        pedido_id = cursor.lastrowid
        for item in itens_validados:
            cursor.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario)"
                " VALUES (?, ?, ?, ?)",
                (pedido_id, item["produto_id"], item["quantidade"], item["preco_unitario"]),
            )
            cursor.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                (item["quantidade"], item["produto_id"]),
            )
        db.commit()
        return pedido_id
    except Exception:
        db.rollback()
        raise


def get_por_usuario(usuario_id, page=1, per_page=50):
    db = get_db()
    cursor = db.cursor()
    offset = (page - 1) * per_page
    cursor.execute(
        """
        SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
               ip.produto_id, ip.quantidade, ip.preco_unitario,
               pr.nome AS produto_nome
        FROM pedidos p
        LEFT JOIN itens_pedido ip ON ip.pedido_id = p.id
        LEFT JOIN produtos pr ON pr.id = ip.produto_id
        WHERE p.usuario_id = ?
        ORDER BY p.id
        LIMIT ? OFFSET ?
        """,
        (usuario_id, per_page, offset),
    )
    return _agrupar_pedidos(cursor.fetchall())


def get_todos(page=1, per_page=50):
    db = get_db()
    cursor = db.cursor()
    offset = (page - 1) * per_page
    cursor.execute(
        """
        SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
               ip.produto_id, ip.quantidade, ip.preco_unitario,
               pr.nome AS produto_nome
        FROM pedidos p
        LEFT JOIN itens_pedido ip ON ip.pedido_id = p.id
        LEFT JOIN produtos pr ON pr.id = ip.produto_id
        ORDER BY p.id
        LIMIT ? OFFSET ?
        """,
        (per_page, offset),
    )
    return _agrupar_pedidos(cursor.fetchall())


def _agrupar_pedidos(rows):
    pedidos: dict = {}
    for row in rows:
        pid = row["id"]
        if pid not in pedidos:
            pedidos[pid] = {
                "id": pid,
                "usuario_id": row["usuario_id"],
                "status": row["status"],
                "total": row["total"],
                "criado_em": row["criado_em"],
                "itens": [],
            }
        if row["produto_id"] is not None:
            pedidos[pid]["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] or "Desconhecido",
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


def atualizar_status(pedido_id, novo_status):
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "UPDATE pedidos SET status = ? WHERE id = ?",
        (novo_status, pedido_id),
    )
    db.commit()


def get_relatorio_agregado():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) AS total, SUM(total) AS faturamento FROM pedidos")
    totais = cursor.fetchone()
    cursor.execute("SELECT status, COUNT(*) AS count FROM pedidos GROUP BY status")
    por_status = {row["status"]: row["count"] for row in cursor.fetchall()}
    return {
        "total_pedidos": totais["total"] or 0,
        "faturamento": totais["faturamento"] or 0.0,
        "por_status": por_status,
    }

import logging

from constants import STATUS_PEDIDO
from database import get_db
import repositories.pedido_repository as pedido_repo

logger = logging.getLogger(__name__)


def criar(usuario_id, itens):
    if not usuario_id:
        raise ValueError("Usuario ID é obrigatório")
    if not itens:
        raise ValueError("Pedido deve ter pelo menos 1 item")

    db = get_db()
    cursor = db.cursor()

    # Validate ALL items before writing anything to avoid partial state
    itens_validados = []
    total = 0.0
    for item in itens:
        produto_id = item.get("produto_id")
        quantidade = item.get("quantidade", 0)
        if not produto_id or quantidade <= 0:
            raise ValueError("Cada item precisa de produto_id e quantidade positiva")

        cursor.execute(
            "SELECT id, nome, preco, estoque FROM produtos WHERE id = ?", (produto_id,)
        )
        produto = cursor.fetchone()
        if produto is None:
            raise ValueError(f"Produto {produto_id} não encontrado")
        if produto["estoque"] < quantidade:
            raise ValueError(f"Estoque insuficiente para {produto['nome']}")

        total += produto["preco"] * quantidade
        itens_validados.append({
            "produto_id": produto_id,
            "quantidade": quantidade,
            "preco_unitario": produto["preco"],
        })

    pedido_id = pedido_repo.criar(usuario_id, itens_validados, total)
    logger.info("Pedido criado: id=%s usuario_id=%s total=%.2f", pedido_id, usuario_id, total)
    return {"pedido_id": pedido_id, "total": total}


def listar_por_usuario(usuario_id, page=1, per_page=50):
    return pedido_repo.get_por_usuario(usuario_id, page, per_page)


def listar_todos(page=1, per_page=50):
    return pedido_repo.get_todos(page, per_page)


def atualizar_status(pedido_id, novo_status):
    if novo_status not in STATUS_PEDIDO:
        raise ValueError(f"Status inválido. Válidos: {STATUS_PEDIDO}")
    pedido_repo.atualizar_status(pedido_id, novo_status)
    logger.info("Status do pedido %s atualizado para %s", pedido_id, novo_status)

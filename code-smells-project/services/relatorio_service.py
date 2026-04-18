import logging

from constants import DESCONTO_TIERS
import repositories.pedido_repository as pedido_repo

logger = logging.getLogger(__name__)


def relatorio_vendas():
    dados = pedido_repo.get_relatorio_agregado()
    faturamento = dados["faturamento"]
    por_status = dados["por_status"]
    total_pedidos = dados["total_pedidos"]

    desconto = _calcular_desconto(faturamento)

    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": por_status.get("pendente", 0),
        "pedidos_aprovados": por_status.get("aprovado", 0),
        "pedidos_cancelados": por_status.get("cancelado", 0),
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }


def _calcular_desconto(faturamento):
    for limite, taxa in DESCONTO_TIERS:
        if faturamento > limite:
            return faturamento * taxa
    return 0.0

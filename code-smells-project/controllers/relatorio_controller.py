import logging
from flask import jsonify
import services.relatorio_service as relatorio_svc

logger = logging.getLogger(__name__)


def relatorio_vendas():
    try:
        return jsonify({"dados": relatorio_svc.relatorio_vendas(), "sucesso": True}), 200
    except Exception:
        logger.exception("Erro ao gerar relatório de vendas")
        return jsonify({"erro": "Erro interno"}), 500

import logging
from flask import request, jsonify
import services.pedido_service as pedido_svc

logger = logging.getLogger(__name__)


def criar_pedido():
    try:
        dados = request.get_json() or {}
        resultado = pedido_svc.criar(dados.get("usuario_id"), dados.get("itens", []))
        return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201
    except ValueError as e:
        return jsonify({"erro": str(e), "sucesso": False}), 400
    except Exception:
        logger.exception("Erro ao criar pedido")
        return jsonify({"erro": "Erro interno"}), 500


def listar_todos_pedidos():
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 50))
    return jsonify({"dados": pedido_svc.listar_todos(page, per_page), "sucesso": True}), 200


def listar_pedidos_usuario(usuario_id):
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 50))
    return jsonify({"dados": pedido_svc.listar_por_usuario(usuario_id, page, per_page), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    try:
        dados = request.get_json() or {}
        pedido_svc.atualizar_status(pedido_id, dados.get("status", ""))
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
    except ValueError as e:
        return jsonify({"erro": str(e)}), 400
    except Exception:
        logger.exception("Erro ao atualizar status do pedido id=%s", pedido_id)
        return jsonify({"erro": "Erro interno"}), 500

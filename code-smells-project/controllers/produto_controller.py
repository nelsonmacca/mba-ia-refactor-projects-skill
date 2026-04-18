import logging
from flask import request, jsonify
import services.produto_service as produto_svc

logger = logging.getLogger(__name__)


def listar_produtos():
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 50))
    return jsonify({"dados": produto_svc.listar(page, per_page), "sucesso": True}), 200


def buscar_produtos():
    termo = request.args.get("q", "")
    categoria = request.args.get("categoria") or None
    preco_min = float(request.args.get("preco_min")) if request.args.get("preco_min") else None
    preco_max = float(request.args.get("preco_max")) if request.args.get("preco_max") else None
    resultados = produto_svc.buscar(termo, categoria, preco_min, preco_max)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


def buscar_produto(id):
    produto = produto_svc.obter(id)
    if not produto:
        return jsonify({"erro": "Produto não encontrado", "sucesso": False}), 404
    return jsonify({"dados": produto, "sucesso": True}), 200


def criar_produto():
    try:
        produto_id = produto_svc.criar(request.get_json())
        return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201
    except ValueError as e:
        return jsonify({"erro": str(e)}), 400
    except Exception:
        logger.exception("Erro ao criar produto")
        return jsonify({"erro": "Erro interno"}), 500


def atualizar_produto(id):
    try:
        produto_svc.atualizar(id, request.get_json())
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200
    except LookupError as e:
        return jsonify({"erro": str(e)}), 404
    except ValueError as e:
        return jsonify({"erro": str(e)}), 400
    except Exception:
        logger.exception("Erro ao atualizar produto id=%s", id)
        return jsonify({"erro": "Erro interno"}), 500


def deletar_produto(id):
    try:
        produto_svc.deletar(id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
    except LookupError as e:
        return jsonify({"erro": str(e)}), 404
    except Exception:
        logger.exception("Erro ao deletar produto id=%s", id)
        return jsonify({"erro": "Erro interno"}), 500

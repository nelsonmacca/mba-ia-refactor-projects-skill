import logging
from flask import request, jsonify
import services.auth_service as auth_svc
import repositories.usuario_repository as usuario_repo

logger = logging.getLogger(__name__)


def listar_usuarios():
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 50))
    return jsonify({"dados": usuario_repo.get_todos(page, per_page), "sucesso": True}), 200


def buscar_usuario(id):
    usuario = usuario_repo.get_por_id(id)
    if not usuario:
        return jsonify({"erro": "Usuário não encontrado"}), 404
    return jsonify({"dados": usuario.to_public_dict(), "sucesso": True}), 200


def criar_usuario():
    try:
        dados = request.get_json() or {}
        uid = auth_svc.registrar(dados.get("nome", ""), dados.get("email", ""), dados.get("senha", ""))
        return jsonify({"dados": {"id": uid}, "sucesso": True}), 201
    except ValueError as e:
        return jsonify({"erro": str(e)}), 400
    except Exception:
        logger.exception("Erro ao criar usuário")
        return jsonify({"erro": "Erro interno"}), 500


def login():
    try:
        dados = request.get_json() or {}
        resultado = auth_svc.login(dados.get("email", ""), dados.get("senha", ""))
        if not resultado:
            return jsonify({"erro": "Email ou senha inválidos", "sucesso": False}), 401
        return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Login OK"}), 200
    except ValueError as e:
        return jsonify({"erro": str(e)}), 400
    except Exception:
        logger.exception("Erro ao realizar login")
        return jsonify({"erro": "Erro interno"}), 500

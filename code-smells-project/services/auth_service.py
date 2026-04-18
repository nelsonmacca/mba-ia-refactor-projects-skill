import logging
from datetime import datetime, timezone, timedelta
from functools import wraps

import jwt
from flask import request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

from config import SECRET_KEY
import repositories.usuario_repository as usuario_repo

logger = logging.getLogger(__name__)

_TOKEN_EXPIRY_HOURS = 24
_ALGORITHM = "HS256"


def registrar(nome, email, senha):
    if not nome or not email or not senha:
        raise ValueError("Nome, email e senha são obrigatórios")
    senha_hash = generate_password_hash(senha)
    usuario_id = usuario_repo.criar(nome, email, senha_hash)
    logger.info("Usuário registrado: email=%s id=%s", email, usuario_id)
    return usuario_id


def login(email, senha):
    if not email or not senha:
        raise ValueError("Email e senha são obrigatórios")
    usuario = usuario_repo.get_por_email(email)
    if not usuario or not check_password_hash(usuario.senha, senha):
        logger.warning("Login falhou: email=%s", email)
        return None
    token = _gerar_token(usuario)
    logger.info("Login bem-sucedido: email=%s", email)
    return {"token": token, "usuario": usuario.to_public_dict()}


def _gerar_token(usuario):
    payload = {
        "sub": usuario.id,
        "email": usuario.email,
        "tipo": usuario.tipo,
        "exp": datetime.now(timezone.utc) + timedelta(hours=_TOKEN_EXPIRY_HOURS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=_ALGORITHM)


def auth_required(f):
    """Decorator that enforces a valid Bearer JWT on the route."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"erro": "Token de autenticação ausente"}), 401
        token = auth_header[7:]
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[_ALGORITHM])
            request.usuario_id = payload["sub"]
            request.usuario_tipo = payload["tipo"]
        except jwt.ExpiredSignatureError:
            return jsonify({"erro": "Token expirado"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"erro": "Token inválido"}), 401
        return f(*args, **kwargs)
    return decorated

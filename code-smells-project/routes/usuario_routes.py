from flask import Blueprint
from controllers import usuario_controller as ctrl

usuario_bp = Blueprint("usuarios", __name__)
usuario_bp.add_url_rule("/usuarios", "listar_usuarios", ctrl.listar_usuarios, methods=["GET"])
usuario_bp.add_url_rule("/usuarios/<int:id>", "buscar_usuario", ctrl.buscar_usuario, methods=["GET"])
usuario_bp.add_url_rule("/usuarios", "criar_usuario", ctrl.criar_usuario, methods=["POST"])
usuario_bp.add_url_rule("/login", "login", ctrl.login, methods=["POST"])

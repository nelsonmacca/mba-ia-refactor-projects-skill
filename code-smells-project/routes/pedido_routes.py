from flask import Blueprint
from controllers import pedido_controller as ctrl
from services.auth_service import auth_required

pedido_bp = Blueprint("pedidos", __name__)
pedido_bp.add_url_rule("/pedidos", "criar_pedido", auth_required(ctrl.criar_pedido), methods=["POST"])
pedido_bp.add_url_rule("/pedidos", "listar_todos_pedidos", ctrl.listar_todos_pedidos, methods=["GET"])
pedido_bp.add_url_rule("/pedidos/usuario/<int:usuario_id>", "listar_pedidos_usuario", ctrl.listar_pedidos_usuario, methods=["GET"])
pedido_bp.add_url_rule("/pedidos/<int:pedido_id>/status", "atualizar_status_pedido", auth_required(ctrl.atualizar_status_pedido), methods=["PUT"])

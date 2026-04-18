from flask import Blueprint
from controllers import produto_controller as ctrl
from services.auth_service import auth_required

produto_bp = Blueprint("produtos", __name__)
produto_bp.add_url_rule("/produtos", "listar_produtos", ctrl.listar_produtos, methods=["GET"])
produto_bp.add_url_rule("/produtos/busca", "buscar_produtos", ctrl.buscar_produtos, methods=["GET"])
produto_bp.add_url_rule("/produtos/<int:id>", "buscar_produto", ctrl.buscar_produto, methods=["GET"])
produto_bp.add_url_rule("/produtos", "criar_produto", ctrl.criar_produto, methods=["POST"])
produto_bp.add_url_rule("/produtos/<int:id>", "atualizar_produto", ctrl.atualizar_produto, methods=["PUT"])
produto_bp.add_url_rule("/produtos/<int:id>", "deletar_produto", auth_required(ctrl.deletar_produto), methods=["DELETE"])

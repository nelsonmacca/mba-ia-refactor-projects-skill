import logging
from flask import Flask, jsonify
from flask_cors import CORS

from config import SECRET_KEY, PORT, DEBUG
from database import get_db
from routes.produto_routes import produto_bp
from routes.usuario_routes import usuario_bp
from routes.pedido_routes import pedido_bp
from routes.relatorio_routes import relatorio_bp
from controllers.health_controller import health_check

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
CORS(app)

app.register_blueprint(produto_bp)
app.register_blueprint(usuario_bp)
app.register_blueprint(pedido_bp)
app.register_blueprint(relatorio_bp)
app.add_url_rule("/health", "health_check", health_check, methods=["GET"])


@app.route("/")
def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": "1.0.0",
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


@app.errorhandler(Exception)
def handle_unexpected(err):
    from werkzeug.exceptions import HTTPException
    if isinstance(err, HTTPException):
        return err
    logger.exception("Unhandled exception")
    return jsonify({"erro": "Erro interno do servidor"}), 500


if __name__ == "__main__":
    get_db()
    logger.info("SERVIDOR INICIADO em http://localhost:%s", PORT)
    app.run(host="0.0.0.0", port=PORT, debug=DEBUG)

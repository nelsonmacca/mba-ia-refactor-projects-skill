import os


def _require(name):
    value = os.environ.get(name)
    if value is None:
        raise RuntimeError(f"Required environment variable '{name}' is not set.")
    return value


SECRET_KEY = _require("SECRET_KEY")
DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
PORT = int(os.environ.get("PORT", "5000"))
DEBUG = os.environ.get("DEBUG", "false").lower() == "true"

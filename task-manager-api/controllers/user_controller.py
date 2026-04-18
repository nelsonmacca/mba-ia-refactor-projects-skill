from flask import request, jsonify
from services import user_service, auth_service
from services.exceptions import ValidationError, NotFoundError, ConflictError, ForbiddenError


def _err(exc, status):
    return jsonify({'error': str(exc)}), status


def get_users():
    return jsonify(user_service.get_all_users()), 200


def get_user(user_id):
    try:
        return jsonify(user_service.get_user_by_id(user_id)), 200
    except NotFoundError as e:
        return _err(e, 404)


def create_user():
    data = request.get_json()
    if not data:
        return _err('Dados inválidos', 400)
    try:
        return jsonify(user_service.create_user(data)), 201
    except ValidationError as e:
        return _err(e, 400)
    except ConflictError as e:
        return _err(e, 409)


def update_user(user_id):
    data = request.get_json()
    if not data:
        return _err('Dados inválidos', 400)
    try:
        return jsonify(user_service.update_user(user_id, data)), 200
    except ValidationError as e:
        return _err(e, 400)
    except NotFoundError as e:
        return _err(e, 404)
    except ConflictError as e:
        return _err(e, 409)


def delete_user(user_id):
    try:
        return jsonify(user_service.delete_user(user_id)), 200
    except NotFoundError as e:
        return _err(e, 404)


def get_user_tasks(user_id):
    try:
        return jsonify(user_service.get_user_tasks(user_id)), 200
    except NotFoundError as e:
        return _err(e, 404)


def login():
    data = request.get_json()
    if not data:
        return _err('Dados inválidos', 400)
    try:
        return jsonify(auth_service.login(data)), 200
    except ValidationError as e:
        return _err(e, 400)
    except NotFoundError as e:
        return _err(e, 401)
    except ForbiddenError as e:
        return _err(e, 403)

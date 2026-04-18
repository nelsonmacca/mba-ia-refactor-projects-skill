from flask import request, jsonify
from services import category_service
from services.exceptions import ValidationError, NotFoundError


def _err(exc, status):
    return jsonify({'error': str(exc)}), status


def get_categories():
    return jsonify(category_service.get_all()), 200


def create_category():
    data = request.get_json()
    if not data:
        return _err('Dados inválidos', 400)
    try:
        return jsonify(category_service.create(data)), 201
    except ValidationError as e:
        return _err(e, 400)


def update_category(cat_id):
    data = request.get_json()
    if not data:
        return _err('Dados inválidos', 400)
    try:
        return jsonify(category_service.update(cat_id, data)), 200
    except NotFoundError as e:
        return _err(e, 404)


def delete_category(cat_id):
    try:
        return jsonify(category_service.delete(cat_id)), 200
    except NotFoundError as e:
        return _err(e, 404)

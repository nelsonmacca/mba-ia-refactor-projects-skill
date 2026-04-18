from flask import request, jsonify
from services import task_service
from services.exceptions import ValidationError, NotFoundError


def _err(exc, status):
    return jsonify({'error': str(exc)}), status


def get_tasks():
    return jsonify(task_service.get_all_tasks()), 200


def get_task(task_id):
    try:
        return jsonify(task_service.get_task_by_id(task_id)), 200
    except NotFoundError as e:
        return _err(e, 404)


def create_task():
    data = request.get_json()
    if not data:
        return _err('Dados inválidos', 400)
    try:
        return jsonify(task_service.create_task(data)), 201
    except ValidationError as e:
        return _err(e, 400)
    except NotFoundError as e:
        return _err(e, 404)


def update_task(task_id):
    data = request.get_json()
    if not data:
        return _err('Dados inválidos', 400)
    try:
        return jsonify(task_service.update_task(task_id, data)), 200
    except ValidationError as e:
        return _err(e, 400)
    except NotFoundError as e:
        return _err(e, 404)


def delete_task(task_id):
    try:
        return jsonify(task_service.delete_task(task_id)), 200
    except NotFoundError as e:
        return _err(e, 404)


def search_tasks():
    q        = request.args.get('q', '')
    status   = request.args.get('status', '')
    priority = request.args.get('priority', '')
    user_id  = request.args.get('user_id', '')
    return jsonify(task_service.search_tasks(q, status, priority, user_id)), 200


def task_stats():
    return jsonify(task_service.get_task_stats()), 200

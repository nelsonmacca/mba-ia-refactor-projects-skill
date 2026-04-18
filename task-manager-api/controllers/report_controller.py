from flask import jsonify
from services import report_service
from services.exceptions import NotFoundError


def _err(exc, status):
    return jsonify({'error': str(exc)}), status


def summary_report():
    return jsonify(report_service.summary_report()), 200


def user_report(user_id):
    try:
        return jsonify(report_service.user_report(user_id)), 200
    except NotFoundError as e:
        return _err(e, 404)

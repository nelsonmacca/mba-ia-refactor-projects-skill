import logging
from flask_jwt_extended import create_access_token
from repositories import user_repository
from services.exceptions import ValidationError, NotFoundError, ForbiddenError

logger = logging.getLogger(__name__)


def login(data):
    email    = (data.get('email')    or '').strip()
    password = (data.get('password') or '').strip()

    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')

    user = user_repository.find_by_email(email)
    if not user or not user.check_password(password):
        raise NotFoundError('Credenciais inválidas')

    if not user.active:
        raise ForbiddenError('Usuário inativo')

    token = create_access_token(identity=str(user.id))
    logger.info("Login successful for user %s", user.id)
    return {
        'message': 'Login realizado com sucesso',
        'user':    user.to_public_dict(),
        'token':   token,
    }

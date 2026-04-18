import logging
import re
from repositories import user_repository, task_repository
from services.exceptions import ValidationError, NotFoundError, ConflictError

logger = logging.getLogger(__name__)

EMAIL_RE = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
VALID_ROLES = ('user', 'admin', 'manager')


def get_all_users():
    users = user_repository.get_all()
    result = []
    for u in users:
        data = u.to_public_dict()
        data['task_count'] = len(u.tasks)
        result.append(data)
    return result


def get_user_by_id(user_id):
    user = user_repository.get_by_id(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')
    data = user.to_public_dict()
    data['tasks'] = [t.to_dict() for t in user.tasks]
    return data


def create_user(data):
    name     = (data.get('name')     or '').strip()
    email    = (data.get('email')    or '').strip()
    password = (data.get('password') or '').strip()
    role     = data.get('role', 'user')

    if not name:
        raise ValidationError('Nome é obrigatório')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    if not EMAIL_RE.match(email):
        raise ValidationError('Email inválido')
    if len(password) < 4:
        raise ValidationError('Senha deve ter no mínimo 4 caracteres')
    if role not in VALID_ROLES:
        raise ValidationError('Role inválido')

    if user_repository.find_by_email(email):
        raise ConflictError('Email já cadastrado')

    from models.user import User
    user = User()
    user.name  = name
    user.email = email
    user.role  = role
    user.set_password(password)

    user_repository.save(user)
    logger.info("User created: %s", user.id)
    return user.to_public_dict()


def update_user(user_id, data):
    user = user_repository.get_by_id(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')

    if 'name' in data:
        user.name = data['name']

    if 'email' in data:
        if not EMAIL_RE.match(data['email']):
            raise ValidationError('Email inválido')
        existing = user_repository.find_by_email(data['email'])
        if existing and existing.id != user_id:
            raise ConflictError('Email já cadastrado')
        user.email = data['email']

    if 'password' in data:
        if len(data['password']) < 4:
            raise ValidationError('Senha muito curta')
        user.set_password(data['password'])

    if 'role' in data:
        if data['role'] not in VALID_ROLES:
            raise ValidationError('Role inválido')
        user.role = data['role']

    if 'active' in data:
        user.active = data['active']

    user_repository.commit()
    logger.info("User updated: %s", user_id)
    return user.to_public_dict()


def delete_user(user_id):
    user = user_repository.get_by_id(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')
    user_repository.delete_with_tasks(user)
    logger.info("User deleted: %s", user_id)
    return {'message': 'Usuário deletado com sucesso'}


def get_user_tasks(user_id):
    user = user_repository.get_by_id(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')
    result = []
    for t in user.tasks:
        task_data = {
            'id':          t.id,
            'title':       t.title,
            'description': t.description,
            'status':      t.status,
            'priority':    t.priority,
            'created_at':  str(t.created_at),
            'due_date':    str(t.due_date) if t.due_date else None,
            'overdue':     t.is_overdue(),
        }
        result.append(task_data)
    return result

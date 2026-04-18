import logging
from datetime import datetime
from repositories import task_repository, user_repository, category_repository
from services.exceptions import ValidationError, NotFoundError
from services.notification_service import notification_service

logger = logging.getLogger(__name__)

VALID_STATUSES = ('pending', 'in_progress', 'done', 'cancelled')


def _enrich(task):
    data = task.to_dict()
    data['overdue']        = task.is_overdue()
    data['user_name']      = task.user.name if task.user else None
    data['category_name']  = task.category.name if task.category else None
    return data


def get_all_tasks():
    pagination = task_repository.get_all(page=1, per_page=9999)
    return [_enrich(t) for t in pagination.items]


def get_task_by_id(task_id):
    task = task_repository.get_by_id(task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    return _enrich(task)


def create_task(data):
    title = (data.get('title') or '').strip()
    if not title:
        raise ValidationError('Título é obrigatório')
    if len(title) < 3:
        raise ValidationError('Título muito curto')
    if len(title) > 200:
        raise ValidationError('Título muito longo')

    status = data.get('status', 'pending')
    if status not in VALID_STATUSES:
        raise ValidationError('Status inválido')

    priority = data.get('priority', 3)
    if not (1 <= priority <= 5):
        raise ValidationError('Prioridade deve ser entre 1 e 5')

    user_id = data.get('user_id')
    if user_id and not user_repository.get_by_id(user_id):
        raise NotFoundError('Usuário não encontrado')

    category_id = data.get('category_id')
    if category_id and not category_repository.get_by_id(category_id):
        raise NotFoundError('Categoria não encontrada')

    from models.task import Task
    task = Task()
    task.title       = title
    task.description = data.get('description', '')
    task.status      = status
    task.priority    = priority
    task.user_id     = user_id
    task.category_id = category_id

    due_date = data.get('due_date')
    if due_date:
        try:
            task.due_date = datetime.strptime(due_date, '%Y-%m-%d')
        except ValueError:
            raise ValidationError('Formato de data inválido. Use YYYY-MM-DD')

    tags = data.get('tags')
    if tags is not None:
        task.tags = ','.join(tags) if isinstance(tags, list) else tags

    task_repository.save(task)
    logger.info("Task created: %s", task.id)

    if user_id:
        user = user_repository.get_by_id(user_id)
        if user:
            notification_service.notify_task_assigned(user, task)

    return task.to_dict()


def update_task(task_id, data):
    task = task_repository.get_by_id(task_id)
    if not task:
        raise NotFoundError('Task não encontrada')

    if 'title' in data:
        title = data['title']
        if len(title) < 3:
            raise ValidationError('Título muito curto')
        if len(title) > 200:
            raise ValidationError('Título muito longo')
        task.title = title

    if 'description' in data:
        task.description = data['description']

    if 'status' in data:
        if data['status'] not in VALID_STATUSES:
            raise ValidationError('Status inválido')
        task.status = data['status']

    if 'priority' in data:
        if not (1 <= data['priority'] <= 5):
            raise ValidationError('Prioridade deve ser entre 1 e 5')
        task.priority = data['priority']

    if 'user_id' in data:
        if data['user_id'] and not user_repository.get_by_id(data['user_id']):
            raise NotFoundError('Usuário não encontrado')
        task.user_id = data['user_id']

    if 'category_id' in data:
        if data['category_id'] and not category_repository.get_by_id(data['category_id']):
            raise NotFoundError('Categoria não encontrada')
        task.category_id = data['category_id']

    if 'due_date' in data:
        if data['due_date']:
            try:
                task.due_date = datetime.strptime(data['due_date'], '%Y-%m-%d')
            except ValueError:
                raise ValidationError('Formato de data inválido')
        else:
            task.due_date = None

    if 'tags' in data:
        tags = data['tags']
        task.tags = ','.join(tags) if isinstance(tags, list) else tags

    task_repository.commit()
    logger.info("Task updated: %s", task_id)
    return task.to_dict()


def delete_task(task_id):
    task = task_repository.get_by_id(task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    task_repository.delete(task)
    logger.info("Task deleted: %s", task_id)
    return {'message': 'Task deletada com sucesso'}


def search_tasks(q='', status='', priority='', user_id=''):
    tasks = task_repository.search(q, status, priority, user_id)
    return [t.to_dict() for t in tasks]


def get_task_stats():
    total       = task_repository.count_all()
    pending     = task_repository.count_by_status('pending')
    in_progress = task_repository.count_by_status('in_progress')
    done        = task_repository.count_by_status('done')
    cancelled   = task_repository.count_by_status('cancelled')

    overdue_count = sum(1 for t in task_repository.get_all_plain() if t.is_overdue())

    return {
        'total':           total,
        'pending':         pending,
        'in_progress':     in_progress,
        'done':            done,
        'cancelled':       cancelled,
        'overdue':         overdue_count,
        'completion_rate': round((done / total) * 100, 2) if total > 0 else 0,
    }

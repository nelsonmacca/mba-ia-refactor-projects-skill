import logging
from repositories import category_repository
from services.exceptions import ValidationError, NotFoundError

logger = logging.getLogger(__name__)


def get_all():
    categories = category_repository.get_all()
    result = []
    for c in categories:
        data = c.to_dict()
        data['task_count'] = category_repository.task_count(c.id)
        result.append(data)
    return result


def create(data):
    name = (data.get('name') or '').strip()
    if not name:
        raise ValidationError('Nome é obrigatório')

    from models.category import Category
    cat = Category()
    cat.name        = name
    cat.description = data.get('description', '')
    cat.color       = data.get('color', '#000000')

    category_repository.save(cat)
    logger.info("Category created: %s", cat.id)
    return cat.to_dict()


def update(cat_id, data):
    cat = category_repository.get_by_id(cat_id)
    if not cat:
        raise NotFoundError('Categoria não encontrada')

    if 'name' in data:
        cat.name = data['name']
    if 'description' in data:
        cat.description = data['description']
    if 'color' in data:
        cat.color = data['color']

    category_repository.commit()
    logger.info("Category updated: %s", cat_id)
    return cat.to_dict()


def delete(cat_id):
    cat = category_repository.get_by_id(cat_id)
    if not cat:
        raise NotFoundError('Categoria não encontrada')
    category_repository.delete(cat)
    logger.info("Category deleted: %s", cat_id)
    return {'message': 'Categoria deletada'}

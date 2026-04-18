from sqlalchemy.orm import joinedload
from database import db
from models.task import Task


def get_all(page=1, per_page=50):
    return (Task.query
            .options(joinedload(Task.user), joinedload(Task.category))
            .paginate(page=page, per_page=per_page, error_out=False))


def get_all_plain():
    return Task.query.all()


def get_by_id(task_id):
    return db.session.get(Task, task_id)


def search(q='', status='', priority='', user_id=''):
    query = Task.query
    if q:
        query = query.filter(db.or_(
            Task.title.like(f'%{q}%'),
            Task.description.like(f'%{q}%'),
        ))
    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == int(priority))
    if user_id:
        query = query.filter(Task.user_id == int(user_id))
    return query.all()


def count_all():
    return Task.query.count()


def count_by_status(status):
    return Task.query.filter_by(status=status).count()


def count_by_priority(priority):
    return Task.query.filter_by(priority=priority).count()


def count_recent(since):
    return Task.query.filter(Task.created_at >= since).count()


def count_done_since(since):
    return Task.query.filter(Task.status == 'done', Task.updated_at >= since).count()


def save(task):
    db.session.add(task)
    db.session.commit()
    return task


def commit():
    db.session.commit()


def rollback():
    db.session.rollback()


def delete(task):
    db.session.delete(task)
    db.session.commit()

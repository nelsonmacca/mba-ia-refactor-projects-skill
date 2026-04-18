from sqlalchemy import func, case
from database import db
from models.user import User
from models.task import Task


def get_all():
    return User.query.all()


def get_by_id(user_id):
    return db.session.get(User, user_id)


def find_by_email(email):
    return User.query.filter_by(email=email).first()


def get_productivity_stats():
    return (
        db.session.query(
            User.id,
            User.name,
            func.count(Task.id).label('total'),
            func.sum(case((Task.status == 'done', 1), else_=0)).label('completed'),
        )
        .outerjoin(Task, Task.user_id == User.id)
        .group_by(User.id)
        .all()
    )


def save(user):
    db.session.add(user)
    db.session.commit()
    return user


def commit():
    db.session.commit()


def rollback():
    db.session.rollback()


def delete_with_tasks(user):
    Task.query.filter_by(user_id=user.id).delete()
    db.session.delete(user)
    db.session.commit()

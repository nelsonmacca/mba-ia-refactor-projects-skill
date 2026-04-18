from database import db
from models.category import Category
from models.task import Task


def get_all():
    return Category.query.all()


def get_by_id(cat_id):
    return db.session.get(Category, cat_id)


def task_count(cat_id):
    return Task.query.filter_by(category_id=cat_id).count()


def save(category):
    db.session.add(category)
    db.session.commit()
    return category


def commit():
    db.session.commit()


def rollback():
    db.session.rollback()


def delete(category):
    db.session.delete(category)
    db.session.commit()

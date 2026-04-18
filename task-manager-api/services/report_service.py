import logging
from datetime import datetime, timezone, timedelta
from repositories import task_repository, user_repository, category_repository
from services.exceptions import NotFoundError

logger = logging.getLogger(__name__)


def summary_report():
    total_tasks      = task_repository.count_all()
    total_users      = len(user_repository.get_all())
    total_categories = len(category_repository.get_all())

    pending     = task_repository.count_by_status('pending')
    in_progress = task_repository.count_by_status('in_progress')
    done        = task_repository.count_by_status('done')
    cancelled   = task_repository.count_by_status('cancelled')

    p1 = task_repository.count_by_priority(1)
    p2 = task_repository.count_by_priority(2)
    p3 = task_repository.count_by_priority(3)
    p4 = task_repository.count_by_priority(4)
    p5 = task_repository.count_by_priority(5)

    now = datetime.now(timezone.utc)
    overdue_count = 0
    overdue_list  = []
    for t in task_repository.get_all_plain():
        if t.is_overdue():
            due = t.due_date
            if due.tzinfo is None:
                due = due.replace(tzinfo=timezone.utc)
            overdue_count += 1
            overdue_list.append({
                'id':          t.id,
                'title':       t.title,
                'due_date':    str(t.due_date),
                'days_overdue': (now - due).days,
            })

    seven_days_ago = now - timedelta(days=7)
    recent_tasks = task_repository.count_recent(seven_days_ago)
    recent_done  = task_repository.count_done_since(seven_days_ago)

    user_productivity = []
    for row in user_repository.get_productivity_stats():
        total     = row.total or 0
        completed = row.completed or 0
        user_productivity.append({
            'user_id':         row.id,
            'user_name':       row.name,
            'total_tasks':     total,
            'completed_tasks': completed,
            'completion_rate': round((completed / total) * 100, 2) if total > 0 else 0,
        })

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks':      total_tasks,
            'total_users':      total_users,
            'total_categories': total_categories,
        },
        'tasks_by_status': {
            'pending':     pending,
            'in_progress': in_progress,
            'done':        done,
            'cancelled':   cancelled,
        },
        'tasks_by_priority': {
            'critical': p1,
            'high':     p2,
            'medium':   p3,
            'low':      p4,
            'minimal':  p5,
        },
        'overdue': {
            'count': overdue_count,
            'tasks': overdue_list,
        },
        'recent_activity': {
            'tasks_created_last_7_days':   recent_tasks,
            'tasks_completed_last_7_days': recent_done,
        },
        'user_productivity': user_productivity,
    }


def user_report(user_id):
    user = user_repository.get_by_id(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')

    total       = 0
    done        = 0
    pending     = 0
    in_progress = 0
    cancelled   = 0
    overdue     = 0
    high_priority = 0

    for t in user.tasks:
        total += 1
        if t.status == 'done':
            done += 1
        elif t.status == 'pending':
            pending += 1
        elif t.status == 'in_progress':
            in_progress += 1
        elif t.status == 'cancelled':
            cancelled += 1
        if t.priority <= 2:
            high_priority += 1
        if t.is_overdue():
            overdue += 1

    return {
        'user': {
            'id':    user.id,
            'name':  user.name,
            'email': user.email,
        },
        'statistics': {
            'total_tasks':     total,
            'done':            done,
            'pending':         pending,
            'in_progress':     in_progress,
            'cancelled':       cancelled,
            'overdue':         overdue,
            'high_priority':   high_priority,
            'completion_rate': round((done / total) * 100, 2) if total > 0 else 0,
        },
    }

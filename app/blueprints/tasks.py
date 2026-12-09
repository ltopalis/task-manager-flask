from flask import Blueprint, abort, jsonify, make_response
from flask_jwt_extended import current_user, jwt_required
from sqlalchemy import select

from ..extensions import db
from ..models import Task
from ..schemas import TaskCreate, TaskListParams, TaskRead, TaskUpdate
from ..validation import parse_body, parse_query

bp = Blueprint("tasks", __name__, url_prefix="/tasks")


@bp.before_request
@jwt_required()
def require_auth():
    pass


def task_json(task: Task) -> dict:
    return TaskRead.model_validate(task).model_dump(mode="json")


def get_task_or_404(task_id: int) -> Task:
    stmt = select(Task).where(Task.id == task_id,
                              Task.owner_id == current_user.id)
    task = db.session.scalar(stmt)
    if task is None:
        abort(make_response(jsonify(detail="Task not found"), 404))
    return task


@bp.post("")
def create_task():
    payload = parse_body(TaskCreate)
    task = Task(**payload.model_dump(), owner_id=current_user.id)
    db.session.add(task)
    db.session.commit()
    db.session.refresh(task)

    return jsonify(task_json(task)), 201


@bp.get("")
def get_tasks():
    params = parse_query(TaskListParams)
    stmt = select(Task).where(Task.owner_id == current_user.id)
    if params.done is not None:
        stmt = stmt.where(Task.done == params.done)

    stmt = stmt.order_by(Task.id).offset(params.skip).limit(params.limit)

    tasks = db.session.scalars(stmt).all()

    return jsonify([task_json(t) for t in tasks])


@bp.get("/<int:task_id>")
def get_task(task_id):
    return jsonify(task_json(get_task_or_404(task_id)))


@bp.patch("/<int:task_id>")
def update_task(task_id):
    task = get_task_or_404(task_id)

    payload = parse_body(TaskUpdate)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)

    db.session.commit()
    db.session.refresh(task)

    return jsonify(task_json(task))


@bp.delete("/<int:task_id>")
def delete_task(task_id):
    task = get_task_or_404(task_id)

    db.session.delete(task)
    db.session.commit()

    return "", 204

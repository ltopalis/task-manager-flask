from flask import abort, jsonify, make_response
from flask_jwt_extended import current_user, jwt_required
from flask_openapi3 import APIBlueprint, Tag
from sqlalchemy import select

from ..extensions import db
from ..models import Task
from ..schemas import TaskCreate, TaskListParams, TaskRead, TaskUpdate, TaskPath

bp = APIBlueprint("tasks", __name__, url_prefix="/tasks",
                  abp_tags=[Tag(name="tasks")], abp_security=[{"jwt": []}])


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


@bp.post("", summary="Create a task", responses={201: TaskRead})
def create_task(body: TaskCreate):
    task = Task(**body.model_dump(), owner_id=current_user.id)
    db.session.add(task)
    db.session.commit()
    db.session.refresh(task)
    return jsonify(task_json(task)), 201


@bp.get("", summary="List your tasks")
def get_tasks(query: TaskListParams):
    stmt = select(Task).where(Task.owner_id == current_user.id)
    if query.done is not None:
        stmt = stmt.where(Task.done == query.done)
    stmt = stmt.order_by(Task.id).offset(query.skip).limit(query.limit)
    tasks = db.session.scalars(stmt).all()
    return jsonify([task_json(t) for t in tasks])


@bp.get("/<int:task_id>", summary="Get one task", responses={200: TaskRead})
def get_task(path: TaskPath):
    return jsonify(task_json(get_task_or_404(path.task_id)))


@bp.patch("/<int:task_id>", summary="Partially update a task", responses={200: TaskRead})
def update_task(path: TaskPath, body: TaskUpdate):
    task = get_task_or_404(path.task_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.session.commit()
    db.session.refresh(task)
    return jsonify(task_json(task))


@bp.delete("/<int:task_id>", summary="Delete a task")
def delete_task(path: TaskPath):
    task = get_task_or_404(path.task_id)
    db.session.delete(task)
    db.session.commit()
    return "", 204

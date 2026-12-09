from flask import Blueprint, jsonify
from flask_jwt_extended import create_access_token, current_user, jwt_required
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..extensions import db, jwt
from ..models import User
from ..schemas import LoginRequest, UserCreate, UserRead
from ..security import DUMMY_HASH, hash_password, verify_password
from ..validation import parse_body

bp = Blueprint("auth", __name__, url_prefix="/auth")


def error(detail: str, status: int):
    return jsonify(detail=detail), status


@jwt.user_lookup_loader
def load_user(_jwt_header, jwt_data):
    try:
        user_id = int(jwt_data["sub"])
    except (KeyError, ValueError):
        return None
    return db.session.get(User, user_id)


@jwt.unauthorized_loader
def missing_token(_reason):
    return error("Not authenticated", 401)


@jwt.invalid_token_loader
def invalid_token(_reason):
    return error("Could not validate credentials", 401)


@jwt.expired_token_loader
def expired_token(_jwt_header, _jwt_payload):
    return error("Could not validate credentials", 401)


@jwt.user_lookup_error_loader
def user_not_found(_jwt_header, _jwt_data):
    return error("Could not validate credentials", 401)


@bp.post("/register")
def user_register():
    payload = parse_body(UserCreate)
    user = User(email=payload.email.lower(),
                hashed_password=hash_password(payload.password))

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("User already exists", 409)

    db.session.refresh(user)
    return jsonify(UserRead.model_validate(user).model_dump(mode='json')), 201


@bp.post("/login")
def user_login():
    payload = parse_body(LoginRequest)
    user = db.session.scalar(select(User).where(
        User.email == payload.email.lower()))

    if user is None:
        verify_password(payload.password, DUMMY_HASH)
        return error("Incorrect email or password", 401)

    check = verify_password(payload.password, user.hashed_password)
    if not check:
        return error("Incorrect email or password", 401)

    token = create_access_token(identity=str(user.id))
    return jsonify(access_token=token, token_type="bearer")


@bp.get("/me")
@jwt_required()
def whoami():
    return jsonify(UserRead.model_validate(current_user).model_dump(mode="json"))

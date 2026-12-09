from flask import jsonify
from flask_openapi3 import APIBlueprint, Tag
from flask_jwt_extended import create_access_token, current_user, jwt_required
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..extensions import db, jwt
from ..models import User
from ..schemas import LoginRequest, UserCreate, UserRead
from ..security import DUMMY_HASH, hash_password, verify_password

bp = APIBlueprint("auth", __name__, url_prefix="/auth",
                  abp_tags=[Tag(name="auth")])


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


@bp.post("/register", summary="Create an account", responses={201: UserRead})
def user_register(body: UserCreate):
    user = User(email=body.email.lower(),
                hashed_password=hash_password(body.password))

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("User already exists", 409)

    db.session.refresh(user)
    return jsonify(UserRead.model_validate(user).model_dump(mode='json')), 201


@bp.post("/login", summary="Log in and get an access token")
def user_login(body: LoginRequest):
    user = db.session.scalar(select(User).where(
        User.email == body.email.lower()))

    if user is None:
        verify_password(body.password, DUMMY_HASH)
        return error("Incorrect email or password", 401)

    check = verify_password(body.password, user.hashed_password)
    if not check:
        return error("Incorrect email or password", 401)

    token = create_access_token(identity=str(user.id))
    return jsonify(access_token=token, token_type="bearer")


@bp.get("/me", summary="Current user", security=[{"jwt": []}], responses={200: UserRead})
@jwt_required()
def whoami():
    return jsonify(UserRead.model_validate(current_user).model_dump(mode="json"))

from flask import jsonify, redirect
from flask_openapi3 import Info, OpenAPI, Tag

from .extensions import db, jwt, migrate
from .validation import validation_error

SECURITY_SCHEMES = {"jwt": {"type": "http",
                            "scheme": "bearer", "bearerFormat": "JWT"}}


def create_app(config_object: str | type = "app.config.Config") -> OpenAPI:
    info = Info(
        title="Task Manager API (Flask)",
        version="1.0.0",
        description="REST API with JWT authentication, per-user tasks, PostgreSQL and Docker"
    )
    app = OpenAPI(
        __name__,
        info=info,
        security_schemes=SECURITY_SCHEMES,
        validation_error_callback=validation_error
    )
    app.config.from_object(config_object)

    for key in ("SQLALCHEMY_DATABASE_URI", "JWT_SECRET_KEY"):
        if not app.config.get(key):
            raise RuntimeError(f"Missing configuration: {key}")

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    from . import models  # noqa: F401
    from .blueprints.auth import bp as auth_bp
    from .blueprints.tasks import bp as tasks_bp

    app.register_api(auth_bp)
    app.register_api(tasks_bp)

    @app.get("/health", tags=[Tag(name="system")], summary="Health check")
    def health():
        return jsonify(status="ok")

    @app.get("/", doc_ui=False)
    def root():
        return redirect("/openapi/swagger")

    return app

from flask import Flask, jsonify

from .extensions import db, jwt, migrate


def create_app(config_object: str | type = "app.config.Config") -> Flask:
    from . import models  # noqa: F401
    from .blueprints.auth import bp as auth_bp
    from .blueprints.tasks import bp as tasks_bp

    app = Flask(__name__)
    app.config.from_object(config_object)
    app.register_blueprint(auth_bp)
    app.register_blueprint(tasks_bp)

    for key in ("SQLALCHEMY_DATABASE_URI", "JWT_SECRET_KEY"):
        if not app.config.get(key):
            raise RuntimeError(f"Missing configuration: {key}")

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    return app

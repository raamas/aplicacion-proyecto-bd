from flask import Flask
from config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    from app.repo_provider import configure as configure_repos
    configure_repos(app.config["DATA_BACKEND"])

    from app.routes.auth_routes import auth_bp
    from app.routes.recepcion import recepcion_bp
    from app.routes.admin import admin_bp
    from app.routes.direccion import direccion_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(recepcion_bp, url_prefix="/recepcion")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(direccion_bp, url_prefix="/direccion")

    @app.context_processor
    def inject_globals():
        from flask import session
        return {
            "current_user": session.get("user"),
            "current_role": session.get("role"),
        }

    return app

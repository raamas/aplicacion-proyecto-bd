from flask import Flask
from config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # CSRF basico sin dependencias extra: token en sesion + campo oculto en formularios POST.
    import secrets
    from flask import request, session, abort

    @app.before_request
    def _csrf_protect():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            token = session.get("csrf_token")
            sent = request.form.get("_csrf_token") or request.headers.get("X-CSRF-Token")
            if not token or not sent or sent != token:
                abort(400, description="CSRF token invalido o ausente.")

    @app.context_processor
    def inject_csrf():
        return {"csrf_token": session.get("csrf_token", "")}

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

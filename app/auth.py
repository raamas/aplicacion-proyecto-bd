import hashlib
import binascii
import hmac
import json
import os
from functools import wraps
from flask import session, redirect, url_for, flash

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "users_config.json")


def _load_users():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def verify_password(stored, password):
    """Verifica una contraseña contra el hash almacenado (salt$hash en hex)."""
    try:
        salt_hex, hash_hex = stored.split("$", 1)
    except ValueError:
        return False
    salt = binascii.unhexlify(salt_hex)
    expected = binascii.unhexlify(hash_hex)
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 260000)
    return hmac.compare_digest(candidate, expected)


def authenticate(username, password):
    """Valida credenciales contra el archivo de configuración.
    Retorna dict con username/rol/nombre o None si no es válido."""
    users = _load_users()
    user = users.get(username)
    if not user:
        return None
    if not verify_password(user["password"], password):
        return None
    return {"username": username, "rol": user["rol"], "nombre": user["nombre"]}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user"):
            flash("Debes iniciar sesión para continuar.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user"):
                flash("Debes iniciar sesión para continuar.", "warning")
                return redirect(url_for("auth.login"))
            if session.get("role") not in roles:
                flash("No tienes permisos para acceder a esta sección.", "danger")
                return redirect(url_for("auth.index"))
            return view(*args, **kwargs)
        return wrapped
    return decorator

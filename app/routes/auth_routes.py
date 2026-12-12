from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app.auth import authenticate

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    if not session.get("user"):
        return redirect(url_for("auth.login"))
    rol = session.get("role")
    if rol == "recepcionista":
        return redirect(url_for("recepcion.dashboard"))
    if rol == "administrador":
        return redirect(url_for("admin.dashboard"))
    if rol == "direccion":
        return redirect(url_for("direccion.dashboard"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user"):
        return redirect(url_for("auth.index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = authenticate(username, password)
        if user:
            session["user"] = user["username"]
            session["role"] = user["rol"]
            session["nombre"] = user["nombre"]
            flash(f"Bienvenido/a, {user['nombre']}.", "success")
            return redirect(url_for("auth.index"))
        flash("Usuario o contraseña incorrectos.", "danger")
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("auth.login"))

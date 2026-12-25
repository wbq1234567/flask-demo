"""用户认证：注册、登录、退出"""
from functools import wraps

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

import db

bp = Blueprint("auth", __name__)


def _safe_next(target):
    """只允许站内相对地址，防止开放重定向"""
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("shop.index")


@bp.route("/register", methods=("GET", "POST"))
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        error = None

        if not 3 <= len(username) <= 20:
            error = "用户名长度需在 3–20 个字符之间"
        elif len(password) < 6:
            error = "密码至少 6 位"
        elif password != confirm:
            error = "两次输入的密码不一致"
        elif db.get_db().execute(
            "SELECT 1 FROM users WHERE username = ?", (username,)
        ).fetchone():
            error = f"用户名 {username} 已被注册"

        if error is None:
            conn = db.get_db()
            conn.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                (username, email, generate_password_hash(password)),
            )
            conn.commit()
            flash("注册成功，请登录", "success")
            return redirect(url_for("auth.login"))

        flash(error, "danger")

    return render_template("auth/register.html")


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = db.get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("用户名或密码错误", "danger")
        else:
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["is_admin"] = bool(user["is_admin"])
            flash(f"欢迎回来，{user['username']}", "success")
            return redirect(_safe_next(request.args.get("next")))

    return render_template("auth/login.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("已退出登录", "info")
    return redirect(url_for("shop.index"))

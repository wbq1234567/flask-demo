"""公共装饰器与小工具"""
import random
import time
from functools import wraps

from flask import abort, flash, redirect, request, session, url_for


def login_required(view):
    """未登录时跳转登录页，并记录原始访问地址"""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("请先登录后再继续操作", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    """要求管理员身份，普通用户返回 403"""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("请先登录管理员账号", "warning")
            return redirect(url_for("auth.login", next=request.path))
        if not session.get("is_admin"):
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def gen_order_no() -> str:
    """订单号：时间戳 + 4 位随机数，例如 202612251530123456"""
    return time.strftime("%Y%m%d%H%M%S") + f"{random.randint(0, 9999):04d}"

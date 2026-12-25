"""应用工厂：配置、蓝图注册、模板过滤器与错误页面"""
import os
from pathlib import Path

from flask import Flask, render_template

import db


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)

    # ---------------- 基础配置 ----------------
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-key-change-me"),
        DATABASE=os.environ.get(
            "DATABASE_PATH", str(Path(app.instance_path) / "shop.sqlite")
        ),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,  # 上传图片上限 2MB
        AUTO_INIT=os.environ.get("AUTO_INIT", "1") == "1",
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    # ---------------- 数据库 ----------------
    db.init_app(app)
    if app.config["AUTO_INIT"]:
        db.ensure_db(app)

    # ---------------- 蓝图 ----------------
    from blueprints.auth import bp as auth_bp
    from blueprints.shop import bp as shop_bp
    from blueprints.cart import bp as cart_bp
    from blueprints.orders import bp as orders_bp
    from blueprints.admin import bp as admin_bp

    app.register_blueprint(shop_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(cart_bp, url_prefix="/cart")
    app.register_blueprint(orders_bp, url_prefix="/orders")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # ---------------- 模板过滤器与全局变量 ----------------
    @app.template_filter("money")
    def money(cents):
        """把“分”格式化为 ￥1,234.00"""
        if cents is None:
            return "￥0.00"
        return "￥{:,.2f}".format(cents / 100)

    @app.template_filter("status_text")
    def status_text(status):
        return {
            "pending": "待付款",
            "paid": "已付款",
            "shipped": "已发货",
            "done": "已完成",
            "cancelled": "已取消",
        }.get(status, status)

    @app.context_processor
    def inject_globals():
        """所有模板都能拿到导航栏所需的购物车数量与分类"""
        from flask import g, session

        count = 0
        if session.get("user_id"):
            row = db.get_db().execute(
                "SELECT COALESCE(SUM(quantity), 0) AS n FROM cart_items WHERE user_id = ?",
                (session["user_id"],),
            ).fetchone()
            count = row["n"]
        categories = db.get_db().execute("SELECT * FROM categories ORDER BY id").fetchall()
        return {"cart_count": count, "nav_categories": categories}

    # ---------------- 错误页面 ----------------
    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, message="页面不存在"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("error.html", code=403, message="没有权限访问该页面"), 403

    @app.errorhandler(413)
    def too_large(e):
        return render_template("error.html", code=413, message="上传的文件超过 2MB"), 413

    return app


app = create_app()


if __name__ == "__main__":
    # 本地开发：python app.py
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)

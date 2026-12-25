"""后台管理：数据看板、商品管理、订单管理"""
import os
import uuid

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.utils import secure_filename

import db
from blueprints.utils import admin_required

bp = Blueprint("admin", __name__)

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def _save_image(file_storage):
    """保存上传的图片，返回文件名；不合法则返回 None"""
    if not file_storage or not file_storage.filename:
        return None
    ext = os.path.splitext(secure_filename(file_storage.filename))[1].lower()
    if ext not in ALLOWED_EXT:
        return None
    name = f"{uuid.uuid4().hex}{ext}"
    folder = os.path.join(current_app.root_path, "static", "uploads")
    os.makedirs(folder, exist_ok=True)
    file_storage.save(os.path.join(folder, name))
    return f"uploads/{name}"


@bp.route("/")
@admin_required
def dashboard():
    conn = db.get_db()
    stats = {
        "product_count": conn.execute("SELECT COUNT(*) n FROM products WHERE is_active = 1").fetchone()["n"],
        "user_count": conn.execute("SELECT COUNT(*) n FROM users").fetchone()["n"],
        "order_count": conn.execute("SELECT COUNT(*) n FROM orders").fetchone()["n"],
        "revenue": conn.execute(
            "SELECT COALESCE(SUM(total_cents), 0) s FROM orders WHERE status IN ('paid','shipped','done')"
        ).fetchone()["s"],
    }
    recent_orders = conn.execute(
        """SELECT o.*, u.username FROM orders o JOIN users u ON u.id = o.user_id
           ORDER BY o.id DESC LIMIT 8"""
    ).fetchall()
    return render_template("admin/dashboard.html", stats=stats, recent_orders=recent_orders)


@bp.route("/products")
@admin_required
def products():
    rows = db.get_db().execute(
        """SELECT p.*, c.name AS category_name FROM products p
           JOIN categories c ON c.id = p.category_id ORDER BY p.id DESC"""
    ).fetchall()
    return render_template("admin/products.html", products=rows)


def _product_form(product=None):
    """商品新增 / 编辑共用的表单处理"""
    conn = db.get_db()
    categories = conn.execute("SELECT * FROM categories ORDER BY id").fetchall()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        subtitle = request.form.get("subtitle", "").strip()
        description = request.form.get("description", "").strip()
        category_id = request.form.get("category_id", type=int)
        try:
            price = float(request.form.get("price", "0"))
            stock = int(request.form.get("stock", "0"))
        except ValueError:
            price, stock = -1, -1

        error = None
        if not name:
            error = "商品名称不能为空"
        elif price < 0:
            error = "价格必须是非负数字"
        elif stock < 0:
            error = "库存必须是非负整数"
        elif not category_id:
            error = "请选择商品分类"

        if error:
            flash(error, "danger")
        else:
            image = product["image"] if product else "default.jpg"
            uploaded = _save_image(request.files.get("image_file"))
            if uploaded:
                image = uploaded
            elif request.form.get("image", "").strip():
                image = request.form["image"].strip()

            price_cents = int(round(price * 100))
            if product is None:
                conn.execute(
                    """INSERT INTO products
                       (name, subtitle, description, price_cents, stock, category_id, image)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (name, subtitle, description, price_cents, stock, category_id, image),
                )
                flash("商品已创建", "success")
            else:
                conn.execute(
                    """UPDATE products SET name=?, subtitle=?, description=?, price_cents=?,
                       stock=?, category_id=?, image=? WHERE id=?""",
                    (name, subtitle, description, price_cents, stock, category_id, image, product["id"]),
                )
                flash("商品已更新", "success")
            conn.commit()
            return redirect(url_for("admin.products"))

    return render_template(
        "admin/product_form.html", product=product, categories=categories
    )


@bp.route("/products/new", methods=("GET", "POST"))
@admin_required
def product_new():
    return _product_form(None)


@bp.route("/products/<int:product_id>/edit", methods=("GET", "POST"))
@admin_required
def product_edit(product_id):
    product = db.get_db().execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    if product is None:
        abort(404)
    return _product_form(product)


@bp.route("/products/<int:product_id>/toggle", methods=("POST",))
@admin_required
def product_toggle(product_id):
    conn = db.get_db()
    product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        abort(404)
    conn.execute(
        "UPDATE products SET is_active = ? WHERE id = ?",
        (0 if product["is_active"] else 1, product_id),
    )
    conn.commit()
    flash("商品已下架" if product["is_active"] else "商品已重新上架", "info")
    return redirect(url_for("admin.products"))


@bp.route("/orders")
@admin_required
def orders():
    status = request.args.get("status", "").strip()
    sql = """SELECT o.*, u.username FROM orders o JOIN users u ON u.id = o.user_id"""
    params = []
    if status:
        sql += " WHERE o.status = ?"
        params.append(status)
    sql += " ORDER BY o.id DESC"
    rows = db.get_db().execute(sql, params).fetchall()
    return render_template("admin/orders.html", orders=rows, status=status)


@bp.route("/orders/<int:order_id>/status", methods=("POST",))
@admin_required
def order_status(order_id):
    new_status = request.form.get("status", "")
    if new_status not in {"pending", "paid", "shipped", "done", "cancelled"}:
        abort(400)
    conn = db.get_db()
    if conn.execute("SELECT 1 FROM orders WHERE id = ?", (order_id,)).fetchone() is None:
        abort(404)
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
    conn.commit()
    flash("订单状态已更新", "success")
    return redirect(url_for("admin.orders"))


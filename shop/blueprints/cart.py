"""购物车：加入、修改数量、删除、查看"""
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

import db
from blueprints.utils import login_required

bp = Blueprint("cart", __name__)


def _item_or_404(item_id):
    item = db.get_db().execute(
        "SELECT * FROM cart_items WHERE id = ? AND user_id = ?",
        (item_id, session["user_id"]),
    ).fetchone()
    if item is None:
        abort(404)
    return item


@bp.route("/")
@login_required
def view_cart():
    rows = db.get_db().execute(
        """SELECT ci.id, ci.quantity, p.id AS product_id, p.name, p.price_cents,
                  p.image, p.stock
           FROM cart_items ci JOIN products p ON p.id = ci.product_id
           WHERE ci.user_id = ? ORDER BY ci.id DESC""",
        (session["user_id"],),
    ).fetchall()
    total = sum(r["price_cents"] * r["quantity"] for r in rows)
    return render_template("cart.html", items=rows, total=total)


@bp.route("/add/<int:product_id>", methods=("POST",))
@login_required
def add(product_id):
    try:
        quantity = max(1, int(request.form.get("quantity", 1)))
    except ValueError:
        quantity = 1

    conn = db.get_db()
    product = conn.execute(
        "SELECT * FROM products WHERE id = ? AND is_active = 1", (product_id,)
    ).fetchone()
    if product is None:
        abort(404)
    if product["stock"] <= 0:
        flash("该商品暂时缺货", "warning")
        return redirect(url_for("shop.product_detail", product_id=product_id))

    existing = conn.execute(
        "SELECT * FROM cart_items WHERE user_id = ? AND product_id = ?",
        (session["user_id"], product_id),
    ).fetchone()

    if existing:
        new_qty = min(existing["quantity"] + quantity, product["stock"])
        conn.execute(
            "UPDATE cart_items SET quantity = ? WHERE id = ?", (new_qty, existing["id"])
        )
    else:
        conn.execute(
            "INSERT INTO cart_items (user_id, product_id, quantity) VALUES (?, ?, ?)",
            (session["user_id"], product_id, min(quantity, product["stock"])),
        )
    conn.commit()
    flash(f"已将「{product['name']}」加入购物车", "success")
    nxt = request.form.get("next", "")
    if not (nxt.startswith("/") and not nxt.startswith("//")):
        nxt = url_for("cart.view_cart")
    return redirect(nxt)


@bp.route("/update/<int:item_id>", methods=("POST",))
@login_required
def update(item_id):
    item = _item_or_404(item_id)
    try:
        quantity = int(request.form.get("quantity", 1))
    except ValueError:
        quantity = 1

    conn = db.get_db()
    stock = conn.execute(
        "SELECT stock FROM products WHERE id = ?", (item["product_id"],)
    ).fetchone()["stock"]

    if quantity <= 0:
        conn.execute("DELETE FROM cart_items WHERE id = ?", (item_id,))
        flash("已从购物车移除该商品", "info")
    elif quantity > stock:
        conn.execute("UPDATE cart_items SET quantity = ? WHERE id = ?", (stock, item_id))
        flash(f"库存不足，数量已调整为 {stock} 件", "warning")
    else:
        conn.execute("UPDATE cart_items SET quantity = ? WHERE id = ?", (quantity, item_id))
    conn.commit()
    return redirect(url_for("cart.view_cart"))


@bp.route("/remove/<int:item_id>", methods=("POST",))
@login_required
def remove(item_id):
    _item_or_404(item_id)
    conn = db.get_db()
    conn.execute("DELETE FROM cart_items WHERE id = ?", (item_id,))
    conn.commit()
    flash("已删除购物车中的商品", "info")
    return redirect(url_for("cart.view_cart"))

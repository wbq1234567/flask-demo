"""订单：结算下单、订单列表、订单详情、取消订单"""
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

import db
from blueprints.utils import gen_order_no, login_required

bp = Blueprint("orders", __name__)


def _cart_rows(conn, user_id):
    return conn.execute(
        """SELECT ci.id AS cart_id, ci.quantity, p.id AS product_id, p.name,
                  p.price_cents, p.stock
           FROM cart_items ci JOIN products p ON p.id = ci.product_id
           WHERE ci.user_id = ? ORDER BY ci.id""",
        (user_id,),
    ).fetchall()


@bp.route("/checkout", methods=("GET", "POST"))
@login_required
def checkout():
    conn = db.get_db()
    items = _cart_rows(conn, session["user_id"])

    if not items:
        flash("购物车是空的，先去挑几件商品吧", "warning")
        return redirect(url_for("shop.index"))

    total = sum(i["price_cents"] * i["quantity"] for i in items)

    if request.method == "POST":
        name = request.form.get("receiver_name", "").strip()
        phone = request.form.get("receiver_phone", "").strip()
        address = request.form.get("address", "").strip()

        error = None
        if not name:
            error = "请填写收货人姓名"
        elif not (phone.isdigit() and 7 <= len(phone) <= 15):
            error = "请填写正确的联系电话"
        elif len(address) < 5:
            error = "收货地址至少 5 个字符"

        if error:
            flash(error, "danger")
            return render_template(
                "checkout.html", items=items, total=total,
                form=request.form,
            )

        try:
            conn.execute("BEGIN IMMEDIATE")  # 加写锁，避免并发超卖
            for item in items:
                cur = conn.execute(
                    """UPDATE products SET stock = stock - ?
                       WHERE id = ? AND stock >= ?""",
                    (item["quantity"], item["product_id"], item["quantity"]),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"「{item['name']}」库存不足，请调整数量")

            order_no = gen_order_no()
            cur = conn.execute(
                """INSERT INTO orders
                   (order_no, user_id, total_cents, status, receiver_name,
                    receiver_phone, address)
                   VALUES (?, ?, ?, 'pending', ?, ?, ?)""",
                (order_no, session["user_id"], total, name, phone, address),
            )
            order_id = cur.lastrowid

            conn.executemany(
                """INSERT INTO order_items
                   (order_id, product_id, product_name, unit_cents, quantity)
                   VALUES (?, ?, ?, ?, ?)""",
                [
                    (order_id, i["product_id"], i["name"], i["price_cents"], i["quantity"])
                    for i in items
                ],
            )
            conn.execute("DELETE FROM cart_items WHERE user_id = ?", (session["user_id"],))
            conn.commit()
        except ValueError as exc:
            conn.rollback()
            flash(str(exc), "danger")
            return redirect(url_for("cart.view_cart"))
        except Exception:
            conn.rollback()
            raise

        flash(f"下单成功，订单号 {order_no}", "success")
        return redirect(url_for("orders.detail", order_id=order_id))

    return render_template("checkout.html", items=items, total=total, form=None)


@bp.route("/")
@login_required
def list_orders():
    rows = db.get_db().execute(
        """SELECT o.*, (SELECT SUM(quantity) FROM order_items WHERE order_id = o.id) AS item_count
           FROM orders o WHERE o.user_id = ? ORDER BY o.id DESC""",
        (session["user_id"],),
    ).fetchall()
    return render_template("orders.html", orders=rows)


@bp.route("/<int:order_id>")
@login_required
def detail(order_id):
    conn = db.get_db()
    order = conn.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, session["user_id"]),
    ).fetchone()
    if order is None:
        abort(404)

    items = conn.execute(
        "SELECT * FROM order_items WHERE order_id = ?", (order_id,)
    ).fetchall()
    return render_template("order_detail.html", order=order, items=items)


@bp.route("/<int:order_id>/pay", methods=("POST",))
@login_required
def pay(order_id):
    """模拟支付：把待付款订单改为已付款"""
    conn = db.get_db()
    order = conn.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, session["user_id"]),
    ).fetchone()
    if order is None:
        abort(404)
    if order["status"] == "pending":
        conn.execute("UPDATE orders SET status = 'paid' WHERE id = ?", (order_id,))
        conn.commit()
        flash("支付成功（模拟），商家将尽快发货", "success")
    return redirect(url_for("orders.detail", order_id=order_id))


@bp.route("/<int:order_id>/cancel", methods=("POST",))
@login_required
def cancel(order_id):
    conn = db.get_db()
    order = conn.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, session["user_id"]),
    ).fetchone()
    if order is None:
        abort(404)
    if order["status"] != "pending":
        flash("只有待付款订单可以取消", "warning")
        return redirect(url_for("orders.detail", order_id=order_id))

    try:
        conn.execute("BEGIN IMMEDIATE")
        # 取消订单需要把库存还回去
        for item in conn.execute(
            "SELECT product_id, quantity FROM order_items WHERE order_id = ?", (order_id,)
        ).fetchall():
            conn.execute(
                "UPDATE products SET stock = stock + ? WHERE id = ?",
                (item["quantity"], item["product_id"]),
            )
        conn.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    flash("订单已取消，库存已恢复", "info")
    return redirect(url_for("orders.detail", order_id=order_id))

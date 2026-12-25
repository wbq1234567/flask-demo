"""前台商品：首页（搜索 / 分类 / 分页）与商品详情"""
from flask import Blueprint, abort, render_template, request

import db

bp = Blueprint("shop", __name__)

PAGE_SIZE = 6


@bp.route("/")
def index():
    q = request.args.get("q", "").strip()
    slug = request.args.get("category", "").strip()
    try:
        page = max(1, int(request.args.get("page", 1)))
    except ValueError:
        page = 1

    where, params = ["p.is_active = 1"], []
    if q:
        where.append("(p.name LIKE ? OR p.subtitle LIKE ? OR p.description LIKE ?)")
        params += [f"%{q}%"] * 3
    if slug:
        where.append("c.slug = ?")
        params.append(slug)

    condition = " AND ".join(where)
    conn = db.get_db()

    total = conn.execute(
        f"""SELECT COUNT(*) AS n FROM products p
            JOIN categories c ON c.id = p.category_id
            WHERE {condition}""",
        params,
    ).fetchone()["n"]
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(page, pages)

    products = conn.execute(
        f"""SELECT p.*, c.name AS category_name, c.slug AS category_slug
            FROM products p JOIN categories c ON c.id = p.category_id
            WHERE {condition}
            ORDER BY p.id DESC
            LIMIT ? OFFSET ?""",
        params + [PAGE_SIZE, (page - 1) * PAGE_SIZE],
    ).fetchall()

    return render_template(
        "index.html",
        products=products,
        q=q,
        slug=slug,
        page=page,
        pages=pages,
        total=total,
    )


@bp.route("/product/<int:product_id>")
def product_detail(product_id):
    conn = db.get_db()
    product = conn.execute(
        """SELECT p.*, c.name AS category_name, c.slug AS category_slug
           FROM products p JOIN categories c ON c.id = p.category_id
           WHERE p.id = ? AND p.is_active = 1""",
        (product_id,),
    ).fetchone()
    if product is None:
        abort(404)

    related = conn.execute(
        """SELECT * FROM products
           WHERE category_id = ? AND id != ? AND is_active = 1
           ORDER BY RANDOM() LIMIT 3""",
        (product["category_id"], product_id),
    ).fetchall()

    return render_template("product.html", product=product, related=related)

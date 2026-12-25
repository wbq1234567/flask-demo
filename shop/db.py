"""数据库访问与初始化（SQLite + 标准库 sqlite3）"""
import sqlite3
from pathlib import Path

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash


def get_db() -> sqlite3.Connection:
    """获取当前请求的数据库连接（每个请求复用同一个连接）"""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row          # 以字段名访问查询结果
        g.db.execute("PRAGMA foreign_keys = ON")  # 打开外键约束
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """执行 schema.sql，重建全部数据表"""
    db = get_db()
    schema = Path(current_app.root_path, "schema.sql").read_text(encoding="utf-8")
    db.executescript(schema)
    db.commit()


# ---------------------------------------------------------------- 种子数据
CATEGORIES = [
    ("数码配件", "digital"),
    ("家居生活", "home"),
    ("咖啡茶饮", "drink"),
    ("箱包出行", "bag"),
]

PRODUCTS = [
    # (名称, 副标题, 描述, 价格(元), 库存, 分类slug, 图片)
    ("静音无线蓝牙耳机", "主动降噪 · 40 小时续航", "双麦克风通话降噪，支持蓝牙 5.3 与低延迟游戏模式，佩戴轻巧无压耳。", 299, 120, "digital", "headphone.jpg"),
    ("75% 机械键盘", "Gasket 结构 · 三模连接", "全键热插拔，PBT 键帽，支持有线 / 蓝牙 / 2.4G 三种连接方式。", 459, 80, "digital", "keyboard.jpg"),
    ("磁吸无线充电宝", "10000mAh · 15W 快充", "超薄机身，支持磁吸对位与 PD 双向快充，可同时为两台设备供电。", 169, 200, "digital", "powerbank.jpg"),
    ("手冲咖啡套装", "V60 滤杯 + 分享壶 + 滤纸", "耐热玻璃材质，螺旋导流设计，适合日常手冲入门。", 138, 60, "drink", "coffee.jpg"),
    ("陶瓷马克杯", "350ml · 哑光釉面", "高温烧制哑光釉，杯口圆润，可微波炉加热与洗碗机清洗。", 49, 300, "home", "mug.jpg"),
    ("原木桌面收纳架", "三层分区 · 免安装", "榉木材质，可放置书本、显示器增高与文具收纳，承重 20kg。", 129, 45, "home", "desk.jpg"),
    ("轻量通勤双肩包", "18L · 独立电脑仓", "防泼水面料，可容纳 15.6 英寸笔记本，背部透气减压设计。", 259, 90, "bag", "backpack.jpg"),
    ("折叠旅行收纳袋", "三件套 · 可压缩", "防水尼龙面料，衣物分类收纳，压缩后体积减少约 40%。", 89, 150, "bag", "packing.jpg"),
    ("冷萃咖啡液", "10 条装 · 0 糖 0 脂", "低温慢萃 12 小时，冷热水皆可冲调，冰箱冷藏风味更佳。", 79, 240, "drink", "coldbrew.jpg"),
]


def seed_db():
    """插入分类、商品与两个演示账号（admin / demo）"""
    db = get_db()
    db.executemany("INSERT INTO categories (name, slug) VALUES (?, ?)", CATEGORIES)
    cat_ids = {row["slug"]: row["id"] for row in db.execute("SELECT id, slug FROM categories")}

    db.executemany(
        """INSERT INTO products
           (name, subtitle, description, price_cents, stock, category_id, image)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        [
            (name, sub, desc, price * 100, stock, cat_ids[slug], img)
            for name, sub, desc, price, stock, slug, img in PRODUCTS
        ],
    )

    db.executemany(
        "INSERT INTO users (username, email, password_hash, is_admin) VALUES (?, ?, ?, ?)",
        [
            ("admin", "admin@example.com", generate_password_hash("admin123"), 1),
            ("demo", "demo@example.com", generate_password_hash("demo123"), 0),
        ],
    )
    db.commit()


def ensure_db(app):
    """首次启动时自动建表并写入演示数据（数据库已存在则跳过）"""
    with app.app_context():
        path = Path(app.config["DATABASE"])
        need = True
        if path.exists():
            try:
                row = get_db().execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='products'"
                ).fetchone()
                need = row is None
            except sqlite3.DatabaseError:
                need = True
        if need:
            app.logger.info("初始化数据库：%s", path)
            init_db()
            seed_db()


# ---------------------------------------------------------------- CLI 命令
def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(seed_db_command)


@click.command("init-db")
def init_db_command():
    """flask init-db：删除并重建所有数据表"""
    init_db()
    click.echo("数据库已初始化。")


@click.command("seed-db")
def seed_db_command():
    """flask seed-db：写入演示商品与账号"""
    seed_db()
    click.echo("演示数据已写入（admin/admin123，demo/demo123）。")

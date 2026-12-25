-- ============================================================
-- 电商网站数据库结构（SQLite）
-- 说明：金额统一以“分”为单位存整数，避免浮点误差
-- ============================================================

DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS cart_items;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS users;

-- 用户表
CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      VARCHAR(32)  NOT NULL UNIQUE,
    email         VARCHAR(120),
    password_hash VARCHAR(255) NOT NULL,
    is_admin      INTEGER      NOT NULL DEFAULT 0,
    created_at    TIMESTAMP    NOT NULL DEFAULT (datetime('now','localtime'))
);

-- 商品分类表
CREATE TABLE categories (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(32) NOT NULL UNIQUE,
    slug VARCHAR(32) NOT NULL UNIQUE
);

-- 商品表
CREATE TABLE products (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        VARCHAR(120) NOT NULL,
    subtitle    VARCHAR(200),
    description TEXT,
    price_cents INTEGER      NOT NULL CHECK (price_cents >= 0),
    stock       INTEGER      NOT NULL DEFAULT 0 CHECK (stock >= 0),
    category_id INTEGER      NOT NULL REFERENCES categories(id),
    image       VARCHAR(200) DEFAULT 'default.jpg',
    is_active   INTEGER      NOT NULL DEFAULT 1,
    created_at  TIMESTAMP    NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE INDEX idx_products_category ON products(category_id);

-- 购物车表：同一用户同一商品只有一条记录
CREATE TABLE cart_items (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    UNIQUE (user_id, product_id)
);

-- 订单主表
CREATE TABLE orders (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    order_no       VARCHAR(32) NOT NULL UNIQUE,
    user_id        INTEGER     NOT NULL REFERENCES users(id),
    total_cents    INTEGER     NOT NULL,
    status         VARCHAR(16) NOT NULL DEFAULT 'pending',  -- pending/paid/shipped/done/cancelled
    receiver_name  VARCHAR(32) NOT NULL,
    receiver_phone VARCHAR(20) NOT NULL,
    address        VARCHAR(200) NOT NULL,
    created_at     TIMESTAMP   NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE INDEX idx_orders_user ON orders(user_id);

-- 订单明细表：保存下单时的商品名称与单价快照
CREATE TABLE order_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id     INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id   INTEGER NOT NULL,
    product_name VARCHAR(120) NOT NULL,
    unit_cents   INTEGER NOT NULL,
    quantity     INTEGER NOT NULL
);



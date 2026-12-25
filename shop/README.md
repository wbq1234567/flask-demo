# 云市 CloudMart —— 电子商务网站

华南理工大学《课程实验报告》配套项目：一个可直接运行的轻量级电子商务网站，覆盖「商品浏览 → 购物车 → 下单 → 支付（模拟）→ 后台管理」完整闭环。

- 后端：Python 3.10+ / Flask 3
- 数据库：SQLite（零安装，文件型）
- 前端：Jinja2 模板 + 原生 CSS（无 CDN 依赖，可离线运行）
- 部署：Gunicorn + Docker，可部署到 Render / Railway / 云服务器

## 一、功能清单

| 模块 | 功能 |
| --- | --- |
| 商品 | 首页展示、关键词搜索、分类筛选、分页（每页 6 件）、商品详情、同类推荐 |
| 用户 | 注册（用户名唯一、密码强度校验）、登录、退出、密码哈希存储（scrypt） |
| 购物车 | 加入购物车、修改数量（自动对齐库存）、删除、实时小计与合计 |
| 订单 | 结算下单（事务 + 库存校验）、模拟支付、取消订单（库存回滚）、订单列表与详情 |
| 后台 | 数据看板（商品数/用户数/订单数/成交额）、商品增改与上下架、图片上传、订单状态流转 |
| 工程 | 应用工厂、蓝图分层、参数化 SQL、404/403/413 错误页、7 个单元测试、Docker 化 |

## 二、目录结构

```
shop/
├─ app.py                 # 应用工厂：配置、蓝图注册、模板过滤器、错误处理
├─ db.py                  # SQLite 连接、建表、种子数据、flask init-db / seed-db
├─ schema.sql             # 6 张表的建表脚本（含索引与约束）
├─ blueprints/
│  ├─ shop.py             # 首页（搜索/分类/分页）、商品详情
│  ├─ auth.py             # 注册、登录、退出
│  ├─ cart.py             # 购物车增删改查
│  ├─ orders.py           # 结算、下单事务、支付、取消、订单列表
│  ├─ admin.py            # 后台看板、商品管理、订单管理
│  └─ utils.py            # login_required / admin_required / 订单号生成
├─ templates/             # Jinja2 模板（前台 + auth + admin）
├─ static/
│  ├─ css/style.css       # 全站样式（响应式）
│  ├─ img/                # 商品图片
│  └─ uploads/            # 后台上传的图片（运行时生成，已 gitignore）
├─ tests/test_app.py      # unittest 冒烟测试
├─ requirements.txt
├─ Dockerfile / render.yaml / Procfile / start.bat
└─ README.md · DEPLOY.md
```

## 三、本地运行（3 步）

```bash
# 1. 安装依赖（建议先建虚拟环境）
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
pip install -r requirements.txt

# 2. 启动（首次启动会自动建表并写入 9 件商品 + 2 个演示账号）
python app.py

# 3. 打开 http://127.0.0.1:5000
```

Windows 用户也可以直接双击 `start.bat`，脚本会自动建虚拟环境、装依赖并打开浏览器。

演示账号：

| 角色 | 用户名 | 密码 |
| --- | --- | --- |
| 普通用户 | `demo` | `demo123` |
| 管理员 | `admin` | `admin123` |

想手动初始化数据库（清空重来）：

```bash
flask --app app init-db     # 仅建表
flask --app app seed-db     # 写入演示数据
```

## 四、部署

完整的四种部署方式（本地、Docker、Render、云服务器 + Nginx）见 **[DEPLOY.md](DEPLOY.md)**。

最短路径：

```bash
docker build -t cloudmart .
docker run -d -p 8000:8000 -v cloudmart-data:/data \
  -e SECRET_KEY=$(python -c "import secrets;print(secrets.token_hex(32))") cloudmart
# 访问 http://服务器IP:8000
```

## 五、配置项（环境变量）

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `SECRET_KEY` | `dev-secret-key-change-me` | 会话签名密钥，**生产环境必须改** |
| `DATABASE_PATH` | `instance/shop.sqlite` | SQLite 文件路径，容器内建议 `/data/shop.sqlite` |
| `AUTO_INIT` | `1` | 数据库不存在时自动建表 + 写演示数据 |
| `PORT` | `5000` | `python app.py` 监听端口 |

## 六、测试

```bash
python -m unittest discover -s tests -v
# Ran 7 tests ... OK
```

覆盖：首页渲染、搜索与分类、未登录拦截、错误密码、加购与下单、普通用户访问后台被拒（403）、管理员看板可访问。

## 七、安全与改进方向

已实现：密码 scrypt 哈希、参数化 SQL 防注入、Jinja2 自动转义防 XSS、CSRF 敏感的写操作全部用 POST、后台 `admin_required` 权限校验、登录跳转白名单、上传文件类型与大小限制、下单使用 `BEGIN IMMEDIATE` 事务避免超卖。

后续可改进：接入真实支付（微信/支付宝沙箱）、引入 CSRF Token、加入 Redis 缓存与搜索、数据库迁移到 MySQL/PostgreSQL、商品图片改对象存储、加入日志与监控。

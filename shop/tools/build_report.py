"""生成《课程实验报告》Word 文档（按实验报告模板封面 + 正文排版）"""
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screenshots"
OUT = ROOT.parent / "实验报告_王柄淇_202430452856.docx"

CN_BODY = "宋体"
CN_HEAD = "黑体"
EN_BODY = "Times New Roman"
MONO = "Consolas"


# ---------------------------------------------------------------- 基础工具
def set_run(run, cn=CN_BODY, en=EN_BODY, size=12, bold=False, color=None):
    run.font.name = en
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), cn)
    rfonts.set(qn("w:ascii"), en)
    rfonts.set(qn("w:hAnsi"), en)


def body(doc, text, size=12, indent=True, space_after=6, align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold=False):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    r = p.add_run(text)
    set_run(r, size=size, bold=bold)
    return p


def h1(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(18)
    pf.space_after = Pt(10)
    pf.line_spacing = 1.4
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run(r, cn=CN_HEAD, en=EN_BODY, size=16, bold=True)
    # 一级标题加下划线条，视觉上更像正式报告
    border = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "999999")
    border.append(bottom)
    p._p.get_or_add_pPr().append(border)
    return p


def h2(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(12)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.4
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run(r, cn=CN_HEAD, en=EN_BODY, size=14, bold=True)
    return p


def h3(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(8)
    pf.space_after = Pt(4)
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run(r, size=12, bold=True)
    return p


def bullet(doc, text, size=12):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.75)
    pf.first_line_indent = Pt(0)
    pf.line_spacing = 1.5
    pf.space_after = Pt(3)
    r = p.add_run("· " + text)
    set_run(r, size=size)
    return p


def shade(cell_or_par, hex_fill):
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear")
    el.set(qn("w:color"), "auto")
    el.set(qn("w:fill"), hex_fill)
    cell_or_par.get_or_add_tcPr().append(el) if hasattr(cell_or_par, "get_or_add_tcPr") else None


def cell_shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def code(doc, text, size=9):
    for line in text.strip("\n").split("\n"):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.5)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        pf.keep_with_next = True
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F4F4F4")
        pPr.append(shd)
        r = p.add_run(line if line else " ")
        set_run(r, cn=MONO, en=MONO, size=size)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run(text)
    set_run(r, size=9, color=(90, 90, 90))


def table(doc, headers, rows, widths=None, font_size=9, header_fill="EDE7DC", align_center=True):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = True
    hdr = t.rows[0].cells
    # 表头跨页重复，并禁止单行被拆到两页
    trPr = t.rows[0]._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        set_run(r, cn=CN_HEAD, size=font_size, bold=True)
        cell_shade(hdr[i], header_fill)
    for row in rows:
        cells = t.add_row().cells
        cant = OxmlElement("w:cantSplit")
        t.rows[-1]._tr.get_or_add_trPr().append(cant)
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (align_center and i > 0) else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(val))
            set_run(r, size=font_size)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def add_page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    set_run(run, size=9)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def picture(doc, name, width_cm=15.2):
    path = SHOTS / name
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))


# ---------------------------------------------------------------- 文档
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin = sec.bottom_margin = Cm(2.54)
sec.left_margin = sec.right_margin = Cm(2.8)
sec.different_first_page_header_footer = True   # 封面不显示页码
add_page_number_footer(sec)

style = doc.styles["Normal"]
style.font.name = EN_BODY
style.font.size = Pt(12)
style.element.rPr.rFonts.set(qn("w:eastAsia"), CN_BODY)

# 封面
for _ in range(3):
    doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("华南理工大学")
set_run(r, size=26, bold=True)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(48)
r = p.add_run("课程实验报告")
set_run(r, size=26, bold=True)

fields = [
    ("实验题目：", "设计并实现一个电子商务网站的开发和在线部署"),
    ("姓名：", "王柄淇"),
    ("学号：", "202430452856"),
    ("班级：", "________________"),
    ("提交日期：", "2027-01-13"),
    ("代码托管地址：", "____________________________"),
    ("部署在线网站：", "____________________________"),
    ("测试账号口令：", "demo / demo123（管理员 admin / admin123）"),
]
for label, value in fields:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(label)
    set_run(r, size=14)
    r2 = p.add_run(value)
    set_run(r2, size=14)
    r2.font.underline = True

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ---------------------------------------------------------------- 正文
h1(doc, "一、实验目的")
body(doc, "本实验以“电子商务网站”为对象，完成从需求分析、系统设计、编码实现到在线部署的完整工程实践，具体目标如下：")
bullet(doc, "掌握 Web 应用的分层结构：路由控制层、业务逻辑层、数据访问层与表现层的职责划分。")
bullet(doc, "掌握关系型数据库设计方法，能够根据业务需求抽象实体、联系与约束，并落地为规范化数据表。")
bullet(doc, "理解并实现电商核心业务闭环：商品浏览、购物车、下单、支付（模拟）、订单状态流转与后台管理。")
bullet(doc, "具备基本的安全意识：密码哈希存储、SQL 注入防护、XSS 转义、权限校验与事务并发控制。")
bullet(doc, "掌握 Python Web 应用的部署方法，能够使用 Gunicorn、Nginx、Docker 将网站发布到公网并稳定运行。")

h1(doc, "二、实验环境")
table(
    doc,
    ["类别", "环境 / 版本", "说明"],
    [
        ["操作系统", "Windows 11（开发）/ Ubuntu 22.04（部署）", "跨平台运行验证"],
        ["编程语言", "Python 3.13.16", "开发与本地测试"],
        ["Web 框架", "Flask 3.1.3", "轻量、蓝图化、便于教学演示"],
        ["数据库", "SQLite 3（文件型）", "零安装，随项目文件迁移"],
        ["WSGI 服务器", "Gunicorn 23.0.0", "生产环境多进程运行"],
        ["反向代理", "Nginx 1.24", "静态资源与 HTTPS 卸载"],
        ["前端", "Jinja2 + 原生 HTML/CSS", "无第三方 CDN 依赖，可离线运行"],
        ["开发工具", "VS Code、Git、Chrome DevTools", "编码、版本管理与调试"],
        ["测试工具", "unittest、Playwright", "接口冒烟测试与页面截图"],
    ],
    widths=[3.2, 7.0, 5.0],
)
caption(doc, "表 2-1  实验软硬件环境")

h1(doc, "三、需求分析")
h2(doc, "3.1 功能需求")
body(doc, "系统面向两类角色：普通消费者与商城管理员。围绕“浏览—加购—下单—履约”的主链路，梳理功能需求如表 3-1 所示。")
table(
    doc,
    ["编号", "模块", "功能描述", "优先级"],
    [
        ["F01", "商品浏览", "首页按上架时间倒序展示商品，含图片、名称、价格、库存", "高"],
        ["F02", "商品检索", "支持关键词模糊搜索（名称/副标题/描述）与分类筛选、分页", "高"],
        ["F03", "商品详情", "展示商品完整信息、库存、配送说明，并推荐同分类商品", "高"],
        ["F04", "用户认证", "注册、登录、退出；用户名唯一，密码不少于 6 位", "高"],
        ["F05", "购物车", "加入购物车、修改数量、删除；数量不得超库存", "高"],
        ["F06", "订单结算", "填写收货信息生成订单，事务扣减库存，清空购物车", "高"],
        ["F07", "支付与取消", "模拟支付改变订单状态；待付款订单可取消并回滚库存", "中"],
        ["F08", "订单查询", "用户查看自己的订单列表与明细，不越权访问他人订单", "高"],
        ["F09", "后台商品管理", "新增、编辑、上下架商品，支持图片上传", "中"],
        ["F10", "后台订单管理", "按状态筛选订单，修改订单状态（发货、完成等）", "中"],
        ["F11", "数据看板", "统计在售商品数、注册用户数、订单数与成交金额", "低"],
    ],
    widths=[1.6, 3.2, 8.6, 2.0],
    font_size=9,
)
caption(doc, "表 3-1  功能需求清单")

h2(doc, "3.2 非功能需求")
bullet(doc, "易用性：三击之内可完成“搜索—加购”；页面在 1440px 与移动端宽度下均可正常浏览。")
bullet(doc, "性能：首页在本地环境响应时间小于 200 ms；列表分页每页 6 件，避免一次性渲染全部数据。")
bullet(doc, "安全性：密码使用 scrypt 哈希；所有 SQL 采用参数化查询；后台接口做管理员校验；写操作统一 POST。")
bullet(doc, "可部署性：依赖仅 2 个 Python 包，支持 Docker 一键构建，可在免费 PaaS 或 1 核 1G 云服务器上运行。")
bullet(doc, "可维护性：按业务拆分蓝图，数据库访问集中封装，配置项通过环境变量注入。")

h2(doc, "3.3 典型用例")
body(doc, "以“用户下单”为例：用户登录后浏览商品并加入购物车，进入购物车调整数量，点击结算填写收货人、电话与地址，系统校验库存并在一个事务内扣减库存、写入订单主表与明细表、清空购物车，随后跳转订单详情页；用户可执行模拟支付，管理员在后台将订单推进为已发货、已完成。若库存不足，事务回滚并提示具体缺货商品。")

h1(doc, "四、系统设计")
h2(doc, "4.1 总体架构")
body(doc, "系统采用经典的 B/S 三层结构，并在 Flask 内部进一步划分为“应用工厂 + 蓝图 + 数据访问层”：")
bullet(doc, "表现层：Jinja2 模板渲染 HTML，CSS 负责响应式布局，浏览器只承担展示与表单提交。")
bullet(doc, "控制层：5 个蓝图（shop、auth、cart、orders、admin）分别处理商品、认证、购物车、订单与后台请求，统一使用装饰器做登录与权限校验。")
bullet(doc, "业务层：下单、取消订单等涉及多表写入的逻辑使用显式事务（BEGIN IMMEDIATE），保证库存与订单数据一致。")
bullet(doc, "数据层：db.py 统一管理 SQLite 连接（请求级复用、请求结束自动关闭），schema.sql 定义表结构与约束。")
body(doc, "请求处理链路为：浏览器 → Nginx（生产环境）→ Gunicorn → Flask 路由 → 业务函数 → SQLite → 模板渲染 → 响应。")

h2(doc, "4.2 技术选型")
table(
    doc,
    ["技术", "选择理由", "替代方案"],
    [
        ["Flask", "轻量、路由与模板直观，适合在一学期内讲清 Web 全流程；蓝图便于模块化", "Django（偏重）、Spring Boot（学习成本高）"],
        ["SQLite", "单文件、零配置，随代码一起交付；支持事务与外键，足以支撑课程演示", "MySQL / PostgreSQL（需额外部署）"],
        ["Jinja2", "模板继承减少重复代码，默认开启 HTML 自动转义，降低 XSS 风险", "前端框架 SPA（需额外构建链）"],
        ["原生 CSS", "无 CDN 依赖，离线也能正常显示，部署到内网或免费平台都不会掉样式", "Bootstrap / Tailwind"],
        ["Gunicorn + Nginx", "生产级 WSGI 与反向代理组合，配置简单、资料丰富", "uWSGI、Waitress"],
        ["Docker", "环境一致性，一条命令完成交付与回滚", "传统手工部署"],
    ],
    widths=[3.4, 8.2, 4.2],
    font_size=9,
)
caption(doc, "表 4-1  技术选型对比")

h2(doc, "4.3 模块划分")
table(
    doc,
    ["模块", "文件", "主要职责"],
    [
        ["应用入口", "app.py", "应用工厂、配置加载、蓝图注册、模板过滤器、错误页"],
        ["数据访问", "db.py / schema.sql", "连接管理、建表、种子数据、CLI 命令"],
        ["商品前台", "blueprints/shop.py", "首页搜索/分类/分页、商品详情与同类推荐"],
        ["用户认证", "blueprints/auth.py", "注册校验、登录会话、退出、跳转白名单"],
        ["购物车", "blueprints/cart.py", "加购、改数量、删除、库存对齐"],
        ["订单", "blueprints/orders.py", "结算、下单事务、模拟支付、取消回滚、订单查询"],
        ["后台", "blueprints/admin.py", "看板统计、商品 CRUD、图片上传、订单状态维护"],
    ],
    widths=[3.2, 6.0, 6.6],
    font_size=9,
)
caption(doc, "表 4-2  系统模块划分")

h2(doc, "4.4 目录结构")
code(
    doc,
    """shop/
├─ app.py                 # 应用工厂与全局配置
├─ db.py                  # SQLite 连接、建表、种子数据
├─ schema.sql             # 6 张业务表定义
├─ blueprints/
│  ├─ shop.py  auth.py  cart.py  orders.py  admin.py  utils.py
├─ templates/             # 前台 / auth / admin 模板
├─ static/css/style.css   # 全站样式（响应式）
├─ static/img/            # 商品图片
├─ tests/test_app.py      # 7 个单元测试
├─ Dockerfile  render.yaml  Procfile  start.bat
└─ README.md  DEPLOY.md""",
)

h2(doc, "4.5 下单业务流程")
body(doc, "下单是本系统一致性要求最高的环节，流程设计如下：")
bullet(doc, "① 校验登录状态，读取当前用户购物车明细；购物车为空则返回首页并提示。")
bullet(doc, "② 校验收货人、联系电话（7–15 位数字）与地址（不少于 5 个字符）。")
bullet(doc, "③ 开启写事务，逐条执行“UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?”。")
bullet(doc, "④ 若任一条更新影响行数为 0，说明库存不足，抛出异常并回滚整个事务。")
bullet(doc, "⑤ 全部扣减成功后写入订单主表（唯一订单号）与订单明细表（保存商品名称与单价快照）。")
bullet(doc, "⑥ 清空该用户购物车并提交事务，跳转订单详情页。")

h1(doc, "五、数据库设计")
h2(doc, "5.1 概念结构")
body(doc, "系统包含 6 个实体：用户、分类、商品、购物车项、订单、订单明细。主要联系为：一个分类包含多个商品（1:N）；一个用户拥有多条购物车记录，一个商品可被多个用户加入购物车，购物车项在“用户—商品”上唯一（M:N 的关联实体）；一个用户可下多个订单（1:N）；一个订单包含多条订单明细（1:N），明细中冗余保存商品名称与单价，避免商品改价影响历史订单。")
body(doc, "金额字段统一以“分”为单位的整数存储（price_cents、total_cents、unit_cents），从根本上避免浮点数累加误差，展示时再通过模板过滤器格式化为“￥1,234.00”。")

h2(doc, "5.2 逻辑结构")
body(doc, "各数据表的字段设计如下（SQLite 类型为动态类型，VARCHAR 等为语义标注）。", indent=True)

table(doc, ["字段", "类型", "约束", "说明"], [
    ["id", "INTEGER", "PK, AUTOINCREMENT", "用户主键"],
    ["username", "VARCHAR(32)", "NOT NULL, UNIQUE", "登录用户名"],
    ["email", "VARCHAR(120)", "—", "邮箱（选填）"],
    ["password_hash", "VARCHAR(255)", "NOT NULL", "scrypt 哈希后的密码"],
    ["is_admin", "INTEGER", "NOT NULL, DEFAULT 0", "1 表示管理员"],
    ["created_at", "TIMESTAMP", "DEFAULT 本地时间", "注册时间"],
], widths=[3.6, 3.6, 5.4, 4.6])
caption(doc, "表 5-1  用户表 users")

table(doc, ["字段", "类型", "约束", "说明"], [
    ["id", "INTEGER", "PK", "分类主键"],
    ["name", "VARCHAR(32)", "NOT NULL, UNIQUE", "分类名称"],
    ["slug", "VARCHAR(32)", "NOT NULL, UNIQUE", "URL 中使用的英文标识"],
], widths=[3.6, 3.6, 5.4, 4.6])
caption(doc, "表 5-2  分类表 categories")

table(doc, ["字段", "类型", "约束", "说明"], [
    ["id", "INTEGER", "PK", "商品主键"],
    ["name", "VARCHAR(120)", "NOT NULL", "商品名称"],
    ["subtitle", "VARCHAR(200)", "—", "卖点副标题"],
    ["description", "TEXT", "—", "详情描述"],
    ["price_cents", "INTEGER", "NOT NULL, CHECK ≥ 0", "价格（分）"],
    ["stock", "INTEGER", "NOT NULL, CHECK ≥ 0", "库存数量"],
    ["category_id", "INTEGER", "FK → categories.id", "所属分类"],
    ["image", "VARCHAR(200)", "DEFAULT 'default.jpg'", "图片文件名"],
    ["is_active", "INTEGER", "NOT NULL, DEFAULT 1", "0 表示已下架"],
    ["created_at", "TIMESTAMP", "DEFAULT 本地时间", "上架时间"],
], widths=[3.6, 3.6, 5.4, 4.6])
caption(doc, "表 5-3  商品表 products")

table(doc, ["字段", "类型", "约束", "说明"], [
    ["id", "INTEGER", "PK", "购物车项主键"],
    ["user_id", "INTEGER", "FK → users.id, ON DELETE CASCADE", "所属用户"],
    ["product_id", "INTEGER", "FK → products.id", "商品"],
    ["quantity", "INTEGER", "NOT NULL, CHECK > 0", "数量"],
    ["—", "—", "UNIQUE(user_id, product_id)", "同一商品仅一条记录"],
], widths=[3.6, 3.6, 5.4, 4.6])
caption(doc, "表 5-4  购物车表 cart_items")

table(doc, ["字段", "类型", "约束", "说明"], [
    ["id", "INTEGER", "PK", "订单主键"],
    ["order_no", "VARCHAR(32)", "NOT NULL, UNIQUE", "订单号（时间戳 + 随机数）"],
    ["user_id", "INTEGER", "FK → users.id", "下单用户"],
    ["total_cents", "INTEGER", "NOT NULL", "订单总额（分）"],
    ["status", "VARCHAR(16)", "NOT NULL, DEFAULT 'pending'", "待付款/已付款/已发货/已完成/已取消"],
    ["receiver_name", "VARCHAR(32)", "NOT NULL", "收货人"],
    ["receiver_phone", "VARCHAR(20)", "NOT NULL", "联系电话"],
    ["address", "VARCHAR(200)", "NOT NULL", "收货地址"],
    ["created_at", "TIMESTAMP", "DEFAULT 本地时间", "下单时间"],
], widths=[3.6, 3.6, 5.4, 4.6])
caption(doc, "表 5-5  订单表 orders")

table(doc, ["字段", "类型", "约束", "说明"], [
    ["id", "INTEGER", "PK", "明细主键"],
    ["order_id", "INTEGER", "FK → orders.id, ON DELETE CASCADE", "所属订单"],
    ["product_id", "INTEGER", "NOT NULL", "商品 ID（不做外键，保留历史）"],
    ["product_name", "VARCHAR(120)", "NOT NULL", "下单时商品名称快照"],
    ["unit_cents", "INTEGER", "NOT NULL", "下单时单价快照（分）"],
    ["quantity", "INTEGER", "NOT NULL", "购买数量"],
], widths=[3.6, 3.6, 5.4, 4.6])
caption(doc, "表 5-6  订单明细表 order_items")

body(doc, "此外，在 products(category_id)、orders(user_id) 上建立索引，加速分类筛选与“我的订单”查询。")

h1(doc, "六、系统实现")
h2(doc, "6.1 应用工厂与蓝图注册")
body(doc, "使用应用工厂模式创建实例，便于测试时注入不同配置；所有可配置项均可通过环境变量覆盖，满足本地开发与线上部署的不同需要。")
code(doc, """def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-key-change-me"),
        DATABASE=os.environ.get("DATABASE_PATH", "instance/shop.sqlite"),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        AUTO_INIT=os.environ.get("AUTO_INIT", "1") == "1",
    )
    if test_config:
        app.config.update(test_config)
    db.init_app(app)
    if app.config["AUTO_INIT"]:
        db.ensure_db(app)          # 首次启动自动建表 + 写演示数据
    app.register_blueprint(shop_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(cart_bp, url_prefix="/cart")
    app.register_blueprint(orders_bp, url_prefix="/orders")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    return app""")

h2(doc, "6.2 用户认证与权限控制")
body(doc, "注册时校验用户名长度与唯一性、密码长度与两次输入一致性，使用 Werkzeug 的 generate_password_hash（scrypt 算法）保存哈希，登录时通过 check_password_hash 校验，绝不明文存储密码。登录成功后将会话中的 user_id、username、is_admin 写入签名 Cookie。")
code(doc, """@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        user = db.get_db().execute(
            "SELECT * FROM users WHERE username = ?",
            (request.form.get("username", "").strip(),)).fetchone()
        if user is None or not check_password_hash(
                user["password_hash"], request.form.get("password", "")):
            flash("用户名或密码错误", "danger")
        else:
            session.clear()
            session["user_id"], session["username"] = user["id"], user["username"]
            session["is_admin"] = bool(user["is_admin"])
            return redirect(_safe_next(request.args.get("next")))
    return render_template("auth/login.html")""")
body(doc, "权限控制通过两个装饰器实现：login_required 在未登录时跳转登录页并携带原始路径；admin_required 额外校验 is_admin，普通用户访问后台返回 403。登录后的跳转目标只允许站内相对路径，避免开放重定向漏洞。")

h2(doc, "6.3 商品检索与分页")
body(doc, "关键词与分类条件动态拼接 WHERE 子句，但值一律通过占位符传参，既支持“名称/副标题/描述”三字段模糊匹配，又避免 SQL 注入。分页使用 LIMIT/OFFSET，并先统计总数以计算总页数，页码越界时自动收敛到最后一页。")
code(doc, """where, params = ["p.is_active = 1"], []
if q:
    where.append("(p.name LIKE ? OR p.subtitle LIKE ? OR p.description LIKE ?)")
    params += [f"%{q}%"] * 3
if slug:
    where.append("c.slug = ?"); params.append(slug)
condition = " AND ".join(where)
total = conn.execute(f"SELECT COUNT(*) AS n FROM products p "
                     f"JOIN categories c ON c.id = p.category_id "
                     f"WHERE {condition}", params).fetchone()["n"]
pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
products = conn.execute(f"SELECT p.*, c.name AS category_name ... "
                        f"LIMIT ? OFFSET ?", params + [PAGE_SIZE, (page - 1) * PAGE_SIZE])""")

h2(doc, "6.4 购物车")
body(doc, "购物车以 (user_id, product_id) 唯一约束保证同一商品只存在一条记录：重复加购时累加数量，并与库存取较小值；修改数量为 0 时直接删除；所有操作都先校验记录归属当前用户，防止通过篡改 URL 操作他人购物车。")

h2(doc, "6.5 订单与库存事务")
body(doc, "下单是唯一涉及多表写入的操作，采用 SQLite 的写事务（BEGIN IMMEDIATE）保证原子性。库存扣减使用带条件的 UPDATE，把“判断库存”和“扣减库存”合并为一条原子语句，从数据库层面杜绝并发超卖。")
code(doc, """try:
    conn.execute("BEGIN IMMEDIATE")            # 取写锁，串行化并发下单
    for item in items:
        cur = conn.execute(
            "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
            (item["quantity"], item["product_id"], item["quantity"]))
        if cur.rowcount == 0:                  # 库存不足 → 整体回滚
            raise ValueError(f"「{item['name']}」库存不足，请调整数量")
    cur = conn.execute(
        "INSERT INTO orders (order_no, user_id, total_cents, status, "
        "receiver_name, receiver_phone, address) VALUES (?, ?, ?, 'pending', ?, ?, ?)",
        (order_no, session["user_id"], total, name, phone, address))
    conn.executemany(
        "INSERT INTO order_items (order_id, product_id, product_name, unit_cents, quantity) "
        "VALUES (?, ?, ?, ?, ?)", rows)
    conn.execute("DELETE FROM cart_items WHERE user_id = ?", (session["user_id"],))
    conn.commit()
except ValueError as exc:
    conn.rollback(); flash(str(exc), "danger")
    return redirect(url_for("cart.view_cart"))""")
body(doc, "取消订单同样在事务中执行：将明细中的数量加回商品库存，再把订单状态置为 cancelled，保证“取消一次、库存只回滚一次”。")

h2(doc, "6.6 后台管理")
body(doc, "后台提供数据看板、商品管理与订单管理三个页面。商品新增/编辑共用同一表单处理函数，价格以元录入、按分入库（四舍五入避免精度损失）；图片支持填写已有文件名或直接上传，上传时校验扩展名白名单（jpg/png/webp/gif）与 2MB 大小上限，并用 UUID 重命名防止覆盖与路径穿越。订单管理支持按状态筛选，并以表单方式将订单推进到已付款、已发货、已完成或已取消。")

h1(doc, "七、系统测试")
h2(doc, "7.1 测试方法")
body(doc, "测试分为两层：一是基于 unittest + Flask test client 的接口级冒烟测试，每次运行在临时目录创建独立数据库，互不干扰；二是基于 Playwright 的端到端人工验证，按真实用户路径完成登录、加购、下单、支付与后台操作，并留存页面截图。")

h2(doc, "7.2 测试用例与结果")
table(
    doc,
    ["编号", "测试项", "输入 / 操作", "预期结果", "结论"],
    [
        ["TC-01", "首页访问", "GET /", "返回 200，展示 9 件商品与分类导航", "通过"],
        ["TC-02", "关键词搜索", "GET /?q=咖啡", "仅返回名称/描述含“咖啡”的商品", "通过"],
        ["TC-03", "分类筛选", "GET /?category=digital", "只展示数码配件类商品", "通过"],
        ["TC-04", "未登录拦截", "未登录访问 /cart/", "跳转登录页并提示“请先登录”", "通过"],
        ["TC-05", "错误密码", "demo / wrong-pass", "提示“用户名或密码错误”，不建立会话", "通过"],
        ["TC-06", "加入购物车", "商品 1，数量 2", "购物车出现该商品，小计 ￥598.00", "通过"],
        ["TC-07", "提交订单", "填写完整收货信息", "生成待付款订单，库存减 2，购物车清空", "通过"],
        ["TC-08", "库存约束", "修改数量超过库存", "数量自动调整为库存上限并提示", "通过"],
        ["TC-09", "越权访问", "普通用户 GET /admin/", "返回 403 禁止访问", "通过"],
        ["TC-10", "后台看板", "管理员 GET /admin/", "返回 200，统计数字正确", "通过"],
        ["TC-11", "取消订单", "待付款订单取消", "状态变为已取消，库存恢复", "通过"],
        ["TC-12", "异常页面", "访问 /product/999", "返回 404 友好错误页", "通过"],
    ],
    widths=[1.7, 3.0, 5.0, 6.2, 1.6],
    font_size=9,
)
caption(doc, "表 7-1  功能测试用例与结果")

body(doc, "自动化测试执行结果如下，7 个用例全部通过：")
code(doc, """$ python -m unittest discover -s tests -v
test_add_to_cart_and_checkout ... ok
test_admin_dashboard ... ok
test_admin_forbidden_for_normal_user ... ok
test_home_page ... ok
test_login_required ... ok
test_search_and_filter ... ok
test_wrong_password ... ok
----------------------------------------------------------------------
Ran 7 tests in 13.178s
OK""")

body(doc, "测试中发现并修复的问题：① 登录页与页头搜索框都用 button[type=submit]，自动化脚本误触搜索按钮，改为限定 .form-card 作用域；② SQLite 的 CURRENT_TIMESTAMP 默认使用 UTC，导致订单时间比本地时间早 8 小时，改用 datetime('now','localtime')；③ 加入购物车后的 next 参数未校验，存在开放重定向风险，增加站内相对路径白名单。")

h1(doc, "八、系统部署")
h2(doc, "8.1 部署架构")
body(doc, "生产环境采用“Nginx + Gunicorn + Flask + SQLite”结构：Nginx 监听 80/443，静态资源由 Nginx 直接返回，动态请求反向代理到本机 8000 端口的 Gunicorn；Gunicorn 以 2 个 worker 进程运行 Flask 应用；SQLite 数据库文件放在独立目录，便于备份与迁移。应用由 systemd 守护，异常退出自动重启。")

h2(doc, "8.2 本地运行")
code(doc, """python -m venv .venv
.venv\\Scripts\\activate            # Windows；macOS/Linux 用 source .venv/bin/activate
pip install -r requirements.txt
python app.py                      # 首次启动自动建表 + 写入演示数据
# 浏览器访问 http://127.0.0.1:5000""")

h2(doc, "8.3 云服务器部署（Ubuntu 22.04）")
body(doc, "以 1 核 2G 云服务器为例，主要步骤如下：")
bullet(doc, "① 安装 python3-venv、nginx，创建 /opt/cloudmart 目录并上传代码。")
bullet(doc, "② 创建虚拟环境并安装依赖：python3 -m venv .venv && .venv/bin/pip install -r requirements.txt。")
bullet(doc, "③ 编写 systemd 服务，ExecStart 指向 .venv/bin/gunicorn -w 2 -b 127.0.0.1:8000 app:app，设置 Restart=always。")
bullet(doc, "④ 配置 Nginx server 块，/static/ 走 alias 直接返回静态文件，其余 proxy_pass 到 127.0.0.1:8000。")
bullet(doc, "⑤ 安全组放行 80/443，使用 certbot 申请免费 HTTPS 证书，实现 HTTP 自动跳转 HTTPS。")
body(doc, "关键配置片段如下：")
code(doc, """[Service]
User=ubuntu
WorkingDirectory=/opt/cloudmart
Environment="SECRET_KEY=<随机字符串>"
Environment="DATABASE_PATH=/opt/cloudmart/instance/shop.sqlite"
ExecStart=/opt/cloudmart/.venv/bin/gunicorn -w 2 -b 127.0.0.1:8000 app:app
Restart=always

server {
    listen 80;
    server_name shop.example.com;
    client_max_body_size 4m;
    location /static/ { alias /opt/cloudmart/static/; expires 7d; }
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}""")

h2(doc, "8.4 容器化与免费平台部署")
body(doc, "项目提供 Dockerfile 与 render.yaml，可两条路径快速上线：")
bullet(doc, "Docker：docker build -t cloudmart . 后运行容器，挂载 /data 卷持久化 SQLite，映射 8000 端口。")
bullet(doc, "Render：将代码推送到 GitHub，新建 Web Service，构建命令 pip install -r requirements.txt，启动命令 gunicorn app:app，配置 SECRET_KEY 环境变量后自动获得 https://xxx.onrender.com 域名。免费实例 15 分钟无访问会休眠，且文件系统为临时存储，适合作为作业演示环境。")
body(doc, "部署完成后需完成自检：首页样式与图片正常、demo 账号可完成下单与支付、admin 账号可进入后台、普通账号访问后台返回 403、重启服务后订单数据仍在。")

body(doc, "本次实验的代码托管地址与在线访问地址见封面，测试账号为 demo / demo123（管理员 admin / admin123）。")

h1(doc, "九、系统运行界面")
body(doc, "下列截图来自系统实际运行结果（1440×950 视口，Chromium 渲染），覆盖前台购物链路与后台管理。")
picture(doc, "01-首页.png")
caption(doc, "图 9-1  商城首页：搜索、分类导航与商品列表")

picture(doc, "02-商品详情.png")
caption(doc, "图 9-2  商品详情页：价格、库存、数量选择与同类推荐")

picture(doc, "04-购物车.png")
caption(doc, "图 9-3  购物车：数量调整、小计与订单摘要")

picture(doc, "05-确认订单.png")
caption(doc, "图 9-4  确认订单：收货信息表单与商品清单")

picture(doc, "07-订单详情.png")
caption(doc, "图 9-5  订单详情：状态标签、商品明细与模拟支付")

picture(doc, "08-后台看板.png")
caption(doc, "图 9-6  后台数据看板：商品、用户、订单与成交金额统计")

picture(doc, "09-后台商品管理.png")
caption(doc, "图 9-7  后台商品管理：商品列表、上下架与编辑入口")

h1(doc, "十、总结与体会")
h2(doc, "10.1 完成情况")
body(doc, "本实验完整实现了实验题目要求的电子商务网站：前台具备商品浏览、搜索、分类、详情、购物车、下单、模拟支付与订单查询；后台具备数据看板、商品管理与订单管理；系统已容器化并提供四种部署方式，7 项自动化测试全部通过，页面在桌面与移动宽度下均可正常使用。")

h2(doc, "10.2 主要收获")
bullet(doc, "理解了“需求—设计—实现—测试—部署”的工程闭环，尤其是数据库约束与事务对业务正确性的决定性作用。")
bullet(doc, "体会到把业务规则下沉到数据库（唯一约束、CHECK、条件 UPDATE）比在应用层写判断更可靠，也更容易应对并发。")
bullet(doc, "认识到安全是设计出来的：参数化查询、模板自动转义、装饰器权限校验、跳转白名单，都是在编码阶段顺手就能做好的事情。")
bullet(doc, "掌握了从开发服务器到 Gunicorn + Nginx 的生产化改造，理解了 WSGI、反向代理与进程守护各自的职责。")

h2(doc, "10.3 不足与改进")
bullet(doc, "支付为模拟实现，未接入真实支付渠道；后续可接入微信支付/支付宝沙箱，并补充支付回调的幂等处理。")
bullet(doc, "SQLite 适合单机演示，写并发能力有限；数据量增大后可迁移到 MySQL/PostgreSQL，并使用连接池。")
bullet(doc, "尚未引入 CSRF Token 与验证码，公开部署时建议补充；同时可增加操作日志与异常监控。")
bullet(doc, "商品图片存放于本地磁盘，多实例部署时会不一致，后续可迁移到对象存储并配合 CDN。")

doc.add_paragraph()
p = doc.add_paragraph()
r = p.add_run("（报告完）")
set_run(r, size=10, color=(120, 120, 120))
p.alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.save(OUT)
print("saved:", OUT)

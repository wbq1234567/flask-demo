"""用 Playwright 生成实验报告所需的系统运行截图（仅开发辅助脚本）"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
OUT = Path(__file__).resolve().parent.parent / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)


def login(page, username, password):
    page.goto(f"{BASE}/auth/login")
    page.fill("input[name=username]", username)
    page.fill("input[name=password]", password)
    page.click(".form-card button[type=submit]")
    page.wait_for_load_state("networkidle")


def shot(page, name, full_page=False):
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / name), full_page=full_page)
    print("saved", name)


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1440, "height": 950}, device_scale_factor=2)
    page = ctx.new_page()

    # 1 首页
    page.goto(BASE)
    shot(page, "01-首页.png")

    # 2 商品详情
    page.goto(f"{BASE}/product/1")
    shot(page, "02-商品详情.png")

    # 3 登录页
    page.goto(f"{BASE}/auth/login")
    shot(page, "03-登录.png")

    # 4 购物车：先加入两件商品
    login(page, "demo", "demo123")
    page.goto(f"{BASE}/product/1")
    page.fill("input[name=quantity]", "2")
    page.click(".buy-form button")
    page.wait_for_load_state("networkidle")
    page.goto(f"{BASE}/product/4")
    page.click(".buy-form button")
    page.wait_for_load_state("networkidle")
    page.goto(f"{BASE}/cart/")
    shot(page, "04-购物车.png")

    # 5 结算页
    page.goto(f"{BASE}/orders/checkout")
    shot(page, "05-确认订单.png")

    # 6 我的订单：若无订单则下一单
    page.goto(f"{BASE}/orders/")
    if page.locator(".order-card").count() == 0:
        page.goto(f"{BASE}/orders/checkout")
        page.fill("input[name=receiver_name]", "王柄淇")
        page.fill("input[name=receiver_phone]", "13800138000")
        page.fill("textarea[name=address]", "广东省广州市天河区五山路 381 号华南理工大学")
        page.click(".form-card button[type=submit]")
        page.wait_for_load_state("networkidle")
        page.goto(f"{BASE}/orders/")
    shot(page, "06-我的订单.png")

    # 7 订单详情 + 模拟支付
    page.locator(".order-card").first.click()
    page.wait_for_load_state("networkidle")
    if page.locator("button:has-text('模拟支付')").count():
        page.click("button:has-text('模拟支付')")
        page.wait_for_load_state("networkidle")
    shot(page, "07-订单详情.png")

    # 8 后台数据看板
    ctx2 = browser.new_context(viewport={"width": 1440, "height": 950}, device_scale_factor=2)
    admin = ctx2.new_page()
    login(admin, "admin", "admin123")
    admin.goto(f"{BASE}/admin/")
    shot(admin, "08-后台看板.png")
    admin.goto(f"{BASE}/admin/products")
    shot(admin, "09-后台商品管理.png")
    admin.goto(f"{BASE}/admin/orders")
    shot(admin, "10-后台订单管理.png")

    browser.close()
    print("done ->", OUT)


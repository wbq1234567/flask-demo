"""基础功能测试（标准库 unittest，可直接 python -m unittest 运行）"""
import tempfile
import unittest
from pathlib import Path

from app import create_app


class ShopTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test",
                "DATABASE": str(Path(self.tmp.name) / "test.sqlite"),
                "AUTO_INIT": True,
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def login(self, username="demo", password="demo123"):
        return self.client.post(
            "/auth/login", data={"username": username, "password": password}, follow_redirects=True
        )

    def test_home_page(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("云市", resp.get_data(as_text=True))

    def test_search_and_filter(self):
        self.assertEqual(self.client.get("/?q=咖啡").status_code, 200)
        self.assertEqual(self.client.get("/?category=digital").status_code, 200)

    def test_login_required(self):
        resp = self.client.get("/cart/", follow_redirects=True)
        self.assertIn("请先登录", resp.get_data(as_text=True))

    def test_wrong_password(self):
        resp = self.login(password="wrong-pass")
        self.assertIn("用户名或密码错误", resp.get_data(as_text=True))

    def test_add_to_cart_and_checkout(self):
        self.login()
        self.client.post("/cart/add/1", data={"quantity": 2})
        cart = self.client.get("/cart/").get_data(as_text=True)
        self.assertIn("静音无线蓝牙耳机", cart)

        resp = self.client.post(
            "/orders/checkout",
            data={
                "receiver_name": "测试用户",
                "receiver_phone": "13800138000",
                "address": "广东省广州市天河区测试路 1 号",
            },
            follow_redirects=True,
        )
        html = resp.get_data(as_text=True)
        self.assertIn("待付款", html)

    def test_admin_forbidden_for_normal_user(self):
        self.login()
        self.assertEqual(self.client.get("/admin/").status_code, 403)

    def test_admin_dashboard(self):
        self.login("admin", "admin123")
        self.assertEqual(self.client.get("/admin/").status_code, 200)


if __name__ == "__main__":
    unittest.main()

# 云市 CloudMart 部署手册

> 目标：把同一个 Flask 应用部署到「本机 / 容器 / 免费 PaaS / 云服务器」四种环境，任选一种即可。
> 所有命令都在项目根目录（含 `app.py` 的那一层）执行。

---

## 0. 前置检查

| 项目 | 要求 |
| --- | --- |
| Python | 3.10 及以上（开发时使用 3.13） |
| 依赖 | 仅 `Flask`、`gunicorn`（见 `requirements.txt`） |
| 磁盘 | 项目约 1 MB，不含虚拟环境 |
| 网络 | 本地运行不需要外网；Render / 云服务器需要 |

验证 Python：

```bash
python --version
```

---

## 1. 方式一：本地运行（答辩演示推荐）

### 1.1 Windows

```powershell
cd 项目目录
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

浏览器打开 <http://127.0.0.1:5000>，看到首页即成功。
或直接双击 `start.bat`（自动完成以上步骤并打开浏览器）。

### 1.2 macOS / Linux

```bash
cd 项目目录
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

### 1.3 首次启动发生了什么

1. `AUTO_INIT=1`，程序检测到 `instance/shop.sqlite` 不存在；
2. 自动执行 `schema.sql` 建 6 张表；
3. 写入 4 个分类、9 件商品、2 个账号（`admin/admin123`、`demo/demo123`）。

如需清空数据重来：删除 `instance/shop.sqlite` 后重启，或执行 `flask --app app init-db && flask --app app seed-db`。

---

## 2. 方式二：Docker（一条命令跑起来）

```bash
# 构建镜像
docker build -t cloudmart .

# 运行：把数据库放在命名卷里，容器重建数据也不会丢
docker run -d --name cloudmart -p 8000:8000 \
  -v cloudmart-data:/data \
  -e SECRET_KEY=请换成一串随机字符 \
  -e DATABASE_PATH=/data/shop.sqlite \
  cloudmart

# 查看日志 / 访问
docker logs -f cloudmart
# http://服务器IP:8000
```

生成随机密钥：

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

常用运维：

```bash
docker restart cloudmart
docker stop cloudmart && docker rm cloudmart
docker exec -it cloudmart sh          # 进入容器
```

> 说明：镜像内 `DATABASE_PATH=/data/shop.sqlite`，`/data` 由卷挂载，因此 SQLite 数据可持久化；`static/uploads/` 里的上传图片位于容器内，如需持久化可再加 `-v cloudmart-uploads:/app/static/uploads`。

---

## 3. 方式三：Render（免费公网地址，最适合交作业）

Render 可以直接读取仓库里的 `render.yaml`，也可以纯网页点点点。

### 3.1 先把代码推到 GitHub

```bash
git init
git add .
git commit -m "feat: 云市电商网站"
git branch -M main
git remote add origin https://github.com/你的用户名/cloudmart.git
git push -u origin main
```

> 本机没有 Git 时：到 <https://git-scm.com/download/win> 安装 Git for Windows，或在 GitHub 网页端 **Add file → Upload files** 直接上传整个项目（不要上传 `.venv`、`instance/`）。

### 3.2 在 Render 创建 Web Service

1. 注册并登录 <https://render.com>（可用 GitHub 账号登录）；
2. **New → Web Service**，连接刚刚的仓库；
3. 按下表填写：

| 配置项 | 值 |
| --- | --- |
| Name | `cloudmart`（决定域名 `https://cloudmart.onrender.com`） |
| Language | `Python 3` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `gunicorn app:app` |
| Instance Type | `Free` |

4. 在 **Environment** 里加两个变量：
   - `SECRET_KEY` = 随机字符串
   - `PYTHON_VERSION` = `3.12.6`（可选，避免默认版本差异）
5. 点 **Create Web Service**，等待 2–3 分钟构建完成，打开给出的 `https://xxx.onrender.com`。

也可以用 Blueprint 一键部署：**New → Blueprint → 选择仓库**，Render 会自动读取 `render.yaml`。

### 3.3 注意事项

- 免费实例 15 分钟无访问会休眠，首次访问需等 30–60 秒唤醒；
- 免费实例的文件系统是**临时的**，重新部署后 SQLite 会回到初始演示数据（演示足够用）。若要长期保存订单，需付费挂载 Disk，并把 `DATABASE_PATH` 指到挂载目录（如 `/var/data/shop.sqlite`）；
- 平台会注入 `PORT` 环境变量，`Procfile` / `render.yaml` 已使用 `gunicorn app:app`，无需硬编码端口。

---

## 4. 方式四：云服务器（阿里云 / 腾讯云 / 华为云 Ubuntu）

以 Ubuntu 22.04、域名 `shop.example.com`、项目路径 `/opt/cloudmart` 为例。

### 4.1 安装运行环境

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip nginx
sudo mkdir -p /opt/cloudmart && sudo chown $USER:$USER /opt/cloudmart
```

### 4.2 上传代码并安装依赖

```bash
# 本机执行（把项目传到服务器）
scp -r ./shop/* ubuntu@服务器IP:/opt/cloudmart/

# 服务器执行
cd /opt/cloudmart
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### 4.3 用 systemd 守护 Gunicorn

```bash
sudo tee /etc/systemd/system/cloudmart.service > /dev/null <<'EOF'
[Unit]
Description=CloudMart Flask App
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/opt/cloudmart
Environment="SECRET_KEY=请换成随机字符串"
Environment="DATABASE_PATH=/opt/cloudmart/instance/shop.sqlite"
ExecStart=/opt/cloudmart/.venv/bin/gunicorn -w 2 -b 127.0.0.1:8000 app:app
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now cloudmart
sudo systemctl status cloudmart      # 看到 active (running)
```

### 4.4 Nginx 反向代理

```bash
sudo tee /etc/nginx/sites-available/cloudmart > /dev/null <<'EOF'
server {
    listen 80;
    server_name shop.example.com;

    client_max_body_size 4m;

    location /static/ {
        alias /opt/cloudmart/static/;
        expires 7d;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/cloudmart /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

### 4.5 开放端口与 HTTPS

```bash
# 云厂商安全组放行 80/443
sudo ufw allow 'Nginx Full'

# 免费证书（需域名已解析到服务器）
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d shop.example.com
```

完成后访问 `https://shop.example.com`。

### 4.6 更新发布

```bash
cd /opt/cloudmart
git pull                      # 或重新 scp 覆盖
.venv/bin/pip install -r requirements.txt
sudo systemctl restart cloudmart
```

---

## 5. 部署自检清单

- [ ] 首页能打开，商品图片与样式正常（说明 `static/` 可访问）
- [ ] 用 `demo/demo123` 能登录、加购、下单、模拟支付
- [ ] 用 `admin/admin123` 能进入 `/admin/`，普通账号访问返回 403
- [ ] 刷新页面后订单仍在（`DATABASE_PATH` 指向持久化目录）
- [ ] `SECRET_KEY` 已替换为随机值（否则会话可被伪造）
- [ ] 生产环境用 `gunicorn` 启动，而不是 `python app.py`

---

## 6. 常见问题

**Q1：启动报 `Address already in use`？**
5000 端口被占用。`python app.py` 前设置 `PORT=5001`，Linux 下可 `lsof -i:5000` 查占用进程。

**Q2：页面样式丢失 / 图片 404？**
Nginx 的 `/static/` alias 路径与实际目录不一致；或部署时漏传 `static/` 目录。

**Q3：容器重启后商品、订单回到初始状态？**
没有挂载 `/data` 卷，SQLite 写在容器临时层。用 `-v cloudmart-data:/data` 重新运行。

**Q4：后台上传的商品图片重启后消失？**
`static/uploads/` 未持久化，按第 2 节说明额外挂载该目录，或改用对象存储。

**Q5：Render 首次访问很慢？**
免费实例会休眠，属正常现象；唤醒后恢复正常。

**Q6：能直接用 `flask run` 上线吗？**
不能，Flask 内置服务器是开发用的。生产请用 `gunicorn app:app`（本项目已配好）。

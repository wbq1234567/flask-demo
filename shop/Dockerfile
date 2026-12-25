# 云市 CloudMart —— 轻量电商站镜像
FROM python:3.12-slim

# 时区与中文字体（仅用于日志时间正确）
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Shanghai \
    DATABASE_PATH=/data/shop.sqlite

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p /data instance

EXPOSE 8000

# 首次启动由 AUTO_INIT=1 自动建表 + 写入演示数据
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:8000", "--access-logfile", "-", "app:app"]

@echo off
chcp 65001 >nul
cd /d %~dp0
echo ============================================
echo   云市 CloudMart 一键启动（Windows）
echo ============================================

if not exist .venv (
    echo [1/3] 创建虚拟环境...
    python -m venv .venv
)

echo [2/3] 安装依赖...
call .venv\Scripts\activate.bat
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt

echo [3/3] 启动服务： http://127.0.0.1:5000
start "" http://127.0.0.1:5000
python app.py
pause

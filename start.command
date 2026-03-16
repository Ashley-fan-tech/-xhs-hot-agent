#!/bin/bash

# 小红书热点搜索 - 一键启动脚本
# 双击此文件即可启动

cd "$(dirname "$0")"

echo "========================================"
echo "   小红书热点搜索 - 启动中..."
echo "========================================"
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "错误: 请先安装 Python3"
    echo "下载地址: https://www.python.org/downloads/"
    read -p "按回车退出..."
    exit 1
fi

# 检查 Node.js
if ! command -v npm &> /dev/null; then
    echo "错误: 请先安装 Node.js"
    echo "下载地址: https://nodejs.org/"
    read -p "按回车退出..."
    exit 1
fi

# 进入后端目录
cd backend

# 首次运行：创建虚拟环境
if [ ! -d "venv" ]; then
    echo "首次运行，正在安装后端依赖..."
    python3 -m venv venv
    source venv/bin/activate
    pip install playwright langchain langchain-anthropic langgraph python-dotenv fastapi uvicorn -i https://pypi.tuna.tsinghua.edu.cn/simple
    playwright install chromium
    echo "后端依赖安装完成!"
else
    source venv/bin/activate
fi

# 启动后端（后台运行）
echo "启动后端服务..."
python api.py &
BACKEND_PID=$!

# 等待后端启动
sleep 3

# 进入前端目录
cd ../frontend

# 首次运行：安装前端依赖
if [ ! -d "node_modules" ]; then
    echo "首次运行，正在安装前端依赖..."
    npm install
    echo "前端依赖安装完成!"
fi

# 启动前端
echo "启动前端服务..."
echo ""
echo "========================================"
echo "   启动成功!"
echo "   浏览器会自动打开 http://localhost:3000"
echo "   关闭此窗口可停止服务"
echo "========================================"
echo ""

npm start

# 前端关闭后，也关闭后端
kill $BACKEND_PID 2>/dev/null

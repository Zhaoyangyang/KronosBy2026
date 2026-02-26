#!/bin/bash

# Kronos Web UI 启动脚本

cd "$(dirname "$0")"

# 检查虚拟环境
if [ -d "../venv" ]; then
    echo "激活虚拟环境..."
    source ../venv/bin/activate
elif [ -d "venv" ]; then
    echo "激活虚拟环境..."
    source venv/bin/activate
else
    echo "警告: 未找到虚拟环境，使用系统Python"
fi

# 安装依赖
echo "检查并安装依赖..."
pip install -q flask flask-cors plotly pandas numpy 2>/dev/null

# 启动应用
echo "启动 Flask 应用..."
echo "访问地址: http://localhost:7070/prediction"
python app.py

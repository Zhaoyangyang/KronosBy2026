#!/bin/bash

echo "========================================"
echo "  Kronos 股票预测 Web UI"
echo "========================================"
echo ""

# 进入脚本所在目录
cd "$(dirname "$0")"

# 激活虚拟环境
if [ -d "../venv" ]; then
    echo "✓ 激活虚拟环境..."
    source ../venv/bin/activate
    PYTHON_CMD="../venv/bin/python"
elif [ -d "venv" ]; then
    echo "✓ 激活虚拟环境..."
    source venv/bin/activate
    PYTHON_CMD="venv/bin/python"
else
    echo "⚠ 未找到虚拟环境，使用系统Python"
    PYTHON_CMD="python"
fi

echo ""
echo "安装必要的依赖..."
$PYTHON_CMD -m pip install -q flask flask-cors 2>/dev/null

echo ""
echo "启动服务器..."
echo "----------------------------------------"
echo "  主页: http://localhost:7070/"
echo "  预测: http://localhost:7070/prediction"
echo "----------------------------------------"
echo ""
echo "按 Ctrl+C 停止服务器"
echo ""

# 启动应用
$PYTHON_CMD prediction_app.py

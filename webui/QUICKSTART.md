# Kronos 股票预测 Web UI - 快速开始

## 启动方法

### 方法 1：使用启动脚本（推荐）

```bash
cd webui
./run_prediction.sh
```

### 方法 2：手动启动

```bash
cd webui
source ../venv/bin/activate
python prediction_app.py
```

## 访问地址

- **主页**: http://localhost:7070/
- **预测页面**: http://localhost:7070/prediction
- **健康检查**: http://localhost:7070/health

## 使用说明

1. 在浏览器中打开 http://localhost:7070/prediction
2. 输入股票代码（例如：513050）
3. 点击"开始预测"按钮
4. 等待预测完成
5. 查看走势图和统计信息

## 支持的股票代码

- A股代码：600000（上证）、000001（深证）等
- 基金代码：513050（中概互联）、159919（沪深300ETF）等

## 注意事项

### 当前版本说明

- **演示模式**：当前使用模拟数据展示功能
- **完整模式**：要使用真实的Kronos模型预测，需要：
  1. 确保模型文件在 `../NeoQuasar/` 目录
  2. 修改代码导入 `predict_future` 函数

### 常见问题

**Q: 提示股票代码不能为空**
A: 确保在输入框中输入了有效的股票代码

**Q: 预测失败**
A: 
- 检查网络连接
- 确认股票代码格式正确（6位数字）
- 查看服务器终端的错误信息

**Q: 无法启动服务器**
A: 
- 确保虚拟环境已激活
- 检查端口7070是否被占用
- 安装依赖：`pip install flask flask-cors`

## API 端点

### POST /predict
请求股票预测

**请求格式**:
```json
{
  "symbol": "513050"
}
```

**响应格式**:
```json
{
  "success": true,
  "historical": {
    "dates": ["2024-01-01", ...],
    "closes": [10.5, 10.3, ...]
  },
  "predicted": {
    "dates": ["2025-01-01", ...],
    "closes": [10.8, 10.9, ...]
  },
  "stats": {
    "historicalCount": 400,
    "predictCount": 120,
    "lastClose": 10.5,
    "predictMax": 11.5
  }
}
```

### GET /health
健康检查端点

**响应**:
```json
{
  "status": "ok",
  "message": "Kronos Web UI is running"
}
```

## 技术栈

- **后端**: Flask (Python)
- **前端**: HTML + JavaScript (Chart.js)
- **图表库**: Chart.js 4.4.1

## 开发模式

应用以 debug 模式运行，修改代码后会自动重载。

## 停止服务器

在终端按 `Ctrl+C` 停止服务器。

## 日志

服务器日志会显示在终端中，包括：
- 请求信息
- 预测进度
- 错误详情

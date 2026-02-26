#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Kronos Web UI - 股票预测
直接集成预测逻辑
"""

import os
import sys
import random
import time
import pandas as pd
import akshare as ak
import requests
from urllib3 import Retry
from requests.adapters import HTTPAdapter
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import urllib3

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入模型
from model import Kronos, KronosTokenizer, KronosPredictor

app = Flask(import_name=__name__)
CORS(app)

# ================= 配置 =================
TOKENIZER_PRETRAINED = "../NeoQuasar/Kronos-Tokenizer-base"
MODEL_PRETRAINED = "../NeoQuasar/Kronos-base"
DEVICE = "cpu"
MAX_CONTEXT = 512
LOOKBACK = 400
PRED_LEN = 30
T = 0.3
TOP_P = 0.7
SAMPLE_COUNT = 1

save_dir = "./outputs"
os.makedirs(save_dir, exist_ok=True)


# ================= 请求配置 =================
class RequestConfig:
    """请求配置类"""
    USER_AGENTS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
    ]
    DELAY_RANGE = (1, 3)
    TIMEOUT = 30
    MAX_RETRIES = 5
    RETRY_DELAY = 5


# ================= 会话管理器 =================
class SessionManager:
    """会话管理器：维护Cookie和连接池"""

    def __init__(self):
        self.session = self._create_session()

    def _create_session(self) -> requests.Session:
        """创建带重试机制的会话"""
        session = requests.Session()
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

        retry_strategy = Retry(
            total=RequestConfig.MAX_RETRIES,
            backoff_factor=2,
            status_forcelist=[408, 429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"],
            raise_on_status=False,
            raise_on_redirect=False
        )

        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=10,
            pool_maxsize=10,
            pool_block=False
        )
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        session.keep_alive = False
        session.headers.update({'Connection': 'close'})

        return session

    def get_random_headers(self):
        """获取随机请求头"""
        return {
            'User-Agent': random.choice(RequestConfig.USER_AGENTS),
            'Referer': 'https://quote.eastmoney.com/',
            'Accept': '*/*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'close',
            'Cache-Control': 'no-cache',
        }

    def close(self):
        """关闭会话"""
        if self.session:
            self.session.close()


def fetch_with_fallback(symbol: str, period: str, start_date: str, end_date: str, adjust: str, max_retries: int = 3, retry_delay: int = 5) -> pd.DataFrame:
    """
    使用多个数据源获取股票数据，提供降级方案
    """

    # 方法1: 使用东方财富 API（带重试）
    for attempt in range(1, max_retries + 1):
        try:
            print(f"🔍 尝试使用东方财富 API ({attempt}/{max_retries})...")
            df = stock_zh_a_hist_min_em(symbol, start_date, end_date, period, adjust)
            if df is not None and not df.empty:
                print("✅ 东方财富 API 获取成功")
                return df
        except Exception as e:
            print(f"⚠️ 东方财富 API 失败: {type(e).__name__}")
            if attempt < max_retries:
                wait_time = retry_delay + random.uniform(1, 2)
                print(f"⏳ 等待 {wait_time:.1f}s 后重试...")
                time.sleep(wait_time)

    raise Exception("所有数据源均无法获取数据")


def stock_zh_a_hist_min_em(
        symbol: str = "000001",
        start_date: str = "2026-02-25 09:30:00",
        end_date: str = "2026-02-25 15:00:00",
        period: str = "5",
        adjust: str = "",
) -> pd.DataFrame:
    """东方财富网-行情首页-沪深京 A 股-每日分时行情"""
    session_manager = SessionManager()
    market_code = 1 if (symbol.startswith("6") or symbol.startswith("5")) else 0
    adjust_map = {
        "": "0",
        "qfq": "1",
        "hfq": "2",
    }
    base_timeout = 30

    headers = session_manager.get_random_headers()

    if period == "1":
        url = "https://push2his.eastmoney.com/api/qt/stock/trends2/get"
        params = {
            "fields1": "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58",
            "ut": "7eea3edcaed734bea9cbfc24409ed989",
            "ndays": "5",
            "iscr": "0",
            "secid": f"{market_code}.{symbol}",
        }

        r = session_manager.session.get(
            url,
            headers=headers,
            timeout=(base_timeout, base_timeout),
            params=params,
            verify=False
        )
        r.raise_for_status()
        data_json = r.json()

        if "data" not in data_json or data_json["data"] is None:
            raise ValueError("API returned empty data")

        if "trends" not in data_json["data"] or not data_json["data"]["trends"]:
            raise ValueError("API returned empty trends data")

        temp_df = pd.DataFrame(
            [item.split(",") for item in data_json["data"]["trends"]]
        )
        temp_df.columns = [
            "时间",
            "开盘",
            "收盘",
            "最高",
            "最低",
            "成交量",
            "成交额",
            "均价",
        ]
        temp_df.index = pd.to_datetime(temp_df["时间"])
        temp_df = temp_df[start_date:end_date]
        temp_df.reset_index(drop=True, inplace=True)
        temp_df["开盘"] = pd.to_numeric(temp_df["开盘"], errors="coerce")
        temp_df["收盘"] = pd.to_numeric(temp_df["收盘"], errors="coerce")
        temp_df["最高"] = pd.to_numeric(temp_df["最高"], errors="coerce")
        temp_df["最低"] = pd.to_numeric(temp_df["最低"], errors="coerce")
        temp_df["成交量"] = pd.to_numeric(temp_df["成交量"], errors="coerce")
        temp_df["成交额"] = pd.to_numeric(temp_df["成交额"], errors="coerce")
        temp_df["均价"] = pd.to_numeric(temp_df["均价"], errors="coerce")
        temp_df["时间"] = pd.to_datetime(temp_df["时间"]).astype(str)
        return temp_df
    else:
        url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        params = {
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            "ut": "7eea3edcaed734bea9cbfc24409ed989",
            "klt": period,
            "fqt": adjust_map[adjust],
            "secid": f"{market_code}.{symbol}",
            "beg": "0",
            "end": "20500000",
        }
        r = session_manager.session.get(
            url,
            headers=headers,
            timeout=(base_timeout, base_timeout),
            params=params,
            verify=False
        )
        r.raise_for_status()
        data_json = r.json()

        if "data" not in data_json or data_json["data"] is None:
            raise ValueError("API returned empty data")

        if "klines" not in data_json["data"] or not data_json["data"]["klines"]:
            raise ValueError("API returned empty klines data")

        temp_df = pd.DataFrame(
            [item.split(",") for item in data_json["data"]["klines"]]
        )
        temp_df.columns = [
            "时间",
            "开盘",
            "收盘",
            "最高",
            "最低",
            "成交量",
            "成交额",
            "振幅",
            "涨跌幅",
            "涨跌额",
            "换手率",
        ]
        temp_df.index = pd.to_datetime(temp_df["时间"])
        temp_df = temp_df[start_date:end_date]
        temp_df.reset_index(drop=True, inplace=True)
        temp_df["开盘"] = pd.to_numeric(temp_df["开盘"], errors="coerce")
        temp_df["收盘"] = pd.to_numeric(temp_df["收盘"], errors="coerce")
        temp_df["最高"] = pd.to_numeric(temp_df["最高"], errors="coerce")
        temp_df["最低"] = pd.to_numeric(temp_df["最低"], errors="coerce")
        temp_df["成交量"] = pd.to_numeric(temp_df["成交量"], errors="coerce")
        temp_df["成交额"] = pd.to_numeric(temp_df["成交额"], errors="coerce")
        temp_df["振幅"] = pd.to_numeric(temp_df["振幅"], errors="coerce")
        temp_df["涨跌幅"] = pd.to_numeric(temp_df["涨跌幅"], errors="coerce")
        temp_df["涨跌额"] = pd.to_numeric(temp_df["涨跌额"], errors="coerce")
        temp_df["换手率"] = pd.to_numeric(temp_df["换手率"], errors="coerce")
        temp_df["时间"] = pd.to_datetime(temp_df["时间"]).astype(str)
        temp_df = temp_df[
            [
                "时间",
                "开盘",
                "收盘",
                "最高",
                "最低",
                "涨跌幅",
                "涨跌额",
                "成交量",
                "成交额",
                "振幅",
                "换手率",
            ]
        ]
        return temp_df


def load_data(symbol: str) -> pd.DataFrame:
    """加载股票数据"""
    print(f"📥 Fetching {symbol} data from multiple sources ...")

    try:
        df = fetch_with_fallback(
            symbol=symbol,
            period="1",
            start_date="2026-02-26 09:30:00",
            end_date="2026-02-26 15:00:00",
            adjust=""
        )

        if df is None or df.empty:
            print(f"❌ 获取的数据为空. Exiting.")
            raise Exception("获取的数据为空")

        print(f"✅ 成功获取 {len(df)} 条记录")
    except Exception as e:
        print(f"❌ 获取数据失败: {type(e).__name__}: {e}")
        raise e

    # Check column names and handle both cases
    if "时间" in df.columns:
        df.rename(columns={
            "时间": "date",
            "开盘": "open",
            "收盘": "close",
            "最高": "high",
            "最低": "low",
            "成交量": "volume",
            "成交额": "amount"
        }, inplace=True)
    elif "日期" in df.columns:
        df.rename(columns={
            "日期": "date",
            "开盘": "open",
            "收盘": "close",
            "最高": "high",
            "最低": "low",
            "成交量": "volume",
            "成交额": "amount"
        }, inplace=True)

    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    # Convert numeric columns
    numeric_cols = ["open", "high", "low", "close", "volume", "amount"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = (
                df[col]
                .astype(str)
                .str.replace(",", "", regex=False)
                .replace({"--": None, "": None})
            )
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Fix invalid open values
    open_bad = (df["open"] == 0) | (df["open"].isna())
    if open_bad.any():
        print(f"⚠️  Fixed {open_bad.sum()} invalid open values.")
        df.loc[open_bad, "open"] = df["close"].shift(1)
        df["open"].fillna(df["close"], inplace=True)

    # Fix missing amount
    if df["amount"].isna().all() or (df["amount"] == 0).all():
        df["amount"] = df["close"] * df["volume"]

    print(f"✅ Data loaded: {len(df)} rows, range: {df['date'].min()} ~ {df['date'].max()}")

    return df


def prepare_inputs(df):
    """准备模型输入"""
    x_df = df.iloc[-LOOKBACK:][["open", "high", "low", "close", "volume", "amount"]]
    x_timestamp = df.iloc[-LOOKBACK:]["date"]

    y_timestamp = pd.date_range(
        start=df["date"].iloc[-1] + pd.Timedelta(minutes=1),
        periods=PRED_LEN,
        freq='min'
    )

    return x_df, pd.Series(x_timestamp), pd.Series(y_timestamp)


def apply_price_limits(pred_df, last_close, limit_rate=0.1):
    """应用涨跌停限制"""
    print(f"🔒 Applying ±{limit_rate * 100:.0f}% price limit ...")

    pred_df = pred_df.reset_index(drop=True)

    cols = ["open", "high", "low", "close"]
    pred_df[cols] = pred_df[cols].astype("float64")

    for i in range(len(pred_df)):
        limit_up = last_close * (1 + limit_rate)
        limit_down = last_close * (1 - limit_rate)

        for col in cols:
            value = pred_df.at[i, col]
            if pd.notna(value):
                clipped = max(min(value, limit_up), limit_down)
                pred_df.at[i, col] = float(clipped)

        last_close = float(pred_df.at[i, "close"])

    return pred_df


# 全局预测器实例
_predictor = None
_tokenizer = None
_model = None

# 全局进度状态
_prediction_progress = {
    'status': 'idle',
    'stage': '',
    'progress': 0,
    'message': ''
}


def update_progress(stage, progress, message):
    """更新预测进度"""
    _prediction_progress.update({
        'status': 'running',
        'stage': stage,
        'progress': progress,
        'message': message
    })
    print(f"📊 进度: {progress}% - {stage}: {message}")


def reset_progress():
    """重置进度"""
    _prediction_progress.update({
        'status': 'idle',
        'stage': '',
        'progress': 0,
        'message': ''
    })


def get_predictor():
    """获取全局预测器实例"""
    global _predictor, _tokenizer, _model
    if _predictor is None:
        print("🚀 首次加载 Kronos 模型...")
        _tokenizer = KronosTokenizer.from_pretrained(TOKENIZER_PRETRAINED)
        _model = Kronos.from_pretrained(MODEL_PRETRAINED)
        _predictor = KronosPredictor(_model, _tokenizer, device=DEVICE, max_context=MAX_CONTEXT)
        print("✅ 模型加载完成")
    return _predictor


def run_prediction(symbol):
    """运行预测逻辑（不保存文件，仅返回数据）"""
    try:
        reset_progress()
        update_progress('初始化', 5, '加载模型...')

        predictor = get_predictor()

        update_progress('加载数据', 15, '正在获取股票数据...')
        df = load_data(symbol)

        update_progress('准备数据', 25, '正在准备输入数据...')
        x_df, x_timestamp, y_timestamp = prepare_inputs(df)

        update_progress('生成预测', 35, '正在生成预测...')
        print("🔮 Generating predictions ...")

        pred_df = predictor.predict(
            df=x_df,
            x_timestamp=x_timestamp,
            y_timestamp=y_timestamp,
            pred_len=PRED_LEN,
            T=T,
            top_p=TOP_P,
            sample_count=SAMPLE_COUNT,
        )

        update_progress('处理结果', 60, '正在处理预测结果...')
        pred_df["date"] = y_timestamp.values

        update_progress('应用限制', 75, '正在应用涨跌停限制...')
        last_close = df["close"].iloc[-1]
        pred_df = apply_price_limits(pred_df, last_close, limit_rate=0.1)

        update_progress('完成', 100, '预测完成!')
        return df, pred_df

    except Exception as e:
        _prediction_progress['status'] = 'error'
        _prediction_progress['message'] = str(e)
        raise e


# ================= Flask 路由 =================
@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/prediction')
def prediction_page():
    """股票预测页面"""
    return render_template('prediction.html')


@app.route('/predict', methods=['POST', 'GET'])
def predict_stock():
    """股票预测端点"""
    try:
        if request.method == 'POST':
            data = request.get_json()
            symbol = data.get('symbol', '').strip()
        else:
            symbol = request.args.get('symbol', '').strip()

        if not symbol:
            return jsonify({'error': '股票代码不能为空'}), 400

        print(f"🔍 开始预测股票 {symbol}...")

        df_hist, df_pred = run_prediction(symbol)

        historical_df = df_hist.tail(LOOKBACK)

        last_close = float(df_hist['close'].iloc[-1])
        stats = {
            'historicalCount': len(historical_df),
            'predictCount': len(df_pred),
            'lastClose': last_close,
            'predictMax': float(df_pred['close'].max())
        }

        historical_data = {
            'dates': historical_df['date'].dt.strftime('%Y-%m-%d %H:%M:%S').tolist(),
            'closes': historical_df['close'].tolist(),
            'opens': historical_df['open'].tolist(),
            'highs': historical_df['high'].tolist(),
            'lows': historical_df['low'].tolist()
        }

        predicted_data = {
            'dates': df_pred['date'].dt.strftime('%Y-%m-%d %H:%M:%S').tolist(),
            'closes': df_pred['close'].tolist(),
            'opens': df_pred['open'].tolist(),
            'highs': df_pred['high'].tolist(),
            'lows': df_pred['low'].tolist()
        }

        print(f"✅ 预测完成: {len(df_pred)} 个数据点")

        return jsonify({
            'success': True,
            'historical': historical_data,
            'predicted': predicted_data,
            'stats': stats,
            'message': f'成功预测股票 {symbol}'
        })

    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"❌ 预测失败: {error_detail}")
        return jsonify({
            'error': f'预测失败: {str(e)}',
            'detail': error_detail
        }), 500


@app.route('/health')
def health():
    """健康检查"""
    return jsonify({
        'status': 'ok',
        'message': 'Kronos Web UI is running'
    })


@app.route('/predict/progress')
def prediction_progress():
    """获取预测进度"""
    return jsonify(_prediction_progress)


if __name__ == '__main__':
    print("=" * 50)
    print("Kronos 股票预测 Web UI")
    print("=" * 50)
    print(f"模型路径: {MODEL_PRETRAINED}")
    print(f"分词器路径: {TOKENIZER_PRETRAINED}")
    print(f"设备: {DEVICE}")
    print(f"预测长度: {PRED_LEN}")
    print("\n启动服务器...")
    print("主页: http://localhost:7070/")
    print("预测页面: http://localhost:7070/prediction")
    print("健康检查: http://localhost:7070/health")
    print("\n按 Ctrl+C 停止服务器")
    print("=" * 50 + "\n")

    app.run(
        debug=True,
        host='0.0.0.0',
        port=7070
    )

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试数据获取功能
"""

import sys
sys.path.append(".")
from prediction_cn_markets_day import stock_zh_a_hist_min_em

def test_data_fetch():
    """测试获取数据"""
    
    # 测试多个股票代码
    test_symbols = ["513050", "000001", "600000"]
    
    for symbol in test_symbols:
        print(f"\n{'='*60}")
        print(f"测试获取股票代码: {symbol}")
        print(f"{'='*60}")
        
        try:
            df = stock_zh_a_hist_min_em(
                symbol=symbol,
                start_date="2025-01-01 09:30:00",
                end_date="2025-12-31 15:00:00",
                period="5",
                adjust=""
            )
            
            if df is not None and not df.empty:
                print(f"✅ 成功获取数据: {len(df)} 条记录")
                print(f"数据列: {list(df.columns)}")
                print(f"\n前 5 条数据:")
                print(df.head())
                print(f"\n数据类型:")
                print(df.dtypes)
            else:
                print(f"❌ 获取的数据为空")
                
        except Exception as e:
            print(f"❌ 获取数据失败: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    test_data_fetch()

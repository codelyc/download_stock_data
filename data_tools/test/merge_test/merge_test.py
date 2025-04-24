import os
import pandas as pd
from data_tools.merge_tools import merge_stock_with_market_indicators # 假设你将前面的代码保存为 

def create_test_environment(base_path: str) -> None:
    """构建用于测试的数据环境"""
    os.makedirs(base_path, exist_ok=True)
    stock_dir = os.path.join(base_path, "stock_daily_k")
    market_dir = os.path.join(base_path, "market_indicators")
    output_dir = os.path.join(base_path, "merged_output")
    os.makedirs(stock_dir, exist_ok=True)
    os.makedirs(market_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    # 个股K线数据：000001 和 000002
    df_stock_1 = pd.DataFrame({
        "date": ["2022-01-01", "2022-01-02"],
        "open": [10.0, 10.5],
        "close": [10.2, 10.8],
    })
    df_stock_2 = pd.DataFrame({
        "date": ["2022-01-01", "2022-01-02"],
        "open": [20.0, 20.5],
        "close": [20.2, 20.8],
    })
    df_stock_1.to_csv(os.path.join(stock_dir, "000001.csv"), index=False)
    df_stock_2.to_csv(os.path.join(stock_dir, "000002.csv"), index=False)

    # 市场指标数据
    df_mkt_20220101 = pd.DataFrame({
        "stock_code": ["000001", "000002"],
        "indicator1": [100, 200],
        "indicator2": [300, 400]
    })
    df_mkt_20220102 = pd.DataFrame({
        "stock_code": ["000001"],  # 故意让 000002 缺失
        "indicator1": [110],
        "indicator2": [310]
    })
    df_mkt_20220101.to_csv(os.path.join(market_dir, "20220101.csv"), index=False)
    df_mkt_20220102.to_csv(os.path.join(market_dir, "20220102.csv"), index=False)


def run_test():
    base_path = os.path.dirname(os.path.abspath(__file__))  # 获取当前文件所在目录
    create_test_environment(base_path)

    merge_stock_with_market_indicators(
        stock_data_dir=os.path.join(base_path, "stock_daily_k"),
        market_indicator_dir=os.path.join(base_path, "market_indicators"),
        output_dir=os.path.join(base_path, "merged_output"),
        indicator_columns=["indicator1", "indicator2"],
        max_workers=2
    )

    # 打印结果以验证
    print("\n 合并后000001.csv：")
    print(pd.read_csv(os.path.join(base_path, "merged_output", "000001_merged.csv")))
    print("\n 合并后000002.csv：")
    print(pd.read_csv(os.path.join(base_path, "merged_output", "000002_merged.csv")))


if __name__ == "__main__":
    run_test()

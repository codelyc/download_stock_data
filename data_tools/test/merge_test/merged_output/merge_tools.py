import os
import pandas as pd
from glob import glob
from typing import List, Optional, Dict
from concurrent.futures import ThreadPoolExecutor


def load_market_data(
    market_indicator_dir: str,
    stock_code_column: str = "stock_code",
    indicator_columns: Optional[List[str]] = None
) -> Dict[str, pd.DataFrame]:
    """
    加载全市场的每日指标数据，并按日期组织为字典。

    参数:
        market_indicator_dir (str): 市场指标文件夹路径。
        stock_code_column (str): 股票代码字段名。
        indicator_columns (List[str] | None): 指定需要的指标列，None 表示保留全部。

    返回:
        Dict[str, pd.DataFrame]: {日期字符串: 对应的指标 DataFrame}
    """
    market_data = {}
    for file_path in glob(os.path.join(market_indicator_dir, "*.csv")):
        date = os.path.basename(file_path).replace(".csv", "")
        df = pd.read_csv(file_path, dtype={stock_code_column: str})
        if indicator_columns:
            df = df[[stock_code_column] + indicator_columns]
        market_data[date] = df.set_index(stock_code_column)
    return market_data


def merge_single_stock(
    stock_file: str,
    market_data: Dict[str, pd.DataFrame],
    output_dir: str,
    stock_code_column: str = "stock_code",
    date_column: str = "date"
) -> None:
    """
    合并单只股票的日K数据与市场指标数据，并输出至指定文件夹。

    参数:
        stock_file (str): 个股 CSV 文件路径。
        market_data (Dict[str, pd.DataFrame]): 按日期组织的市场指标数据。
        output_dir (str): 输出文件夹路径。
        stock_code_column (str): 股票代码字段名。
        date_column (str): 日期字段名。
    """
    stock_code = os.path.basename(stock_file).replace(".csv", "")
    df_stock = pd.read_csv(stock_file)
    df_stock[date_column] = pd.to_datetime(df_stock[date_column]).dt.strftime('%Y%m%d')

    indicator_records = []

    for _, row in df_stock.iterrows():
        date = row[date_column]
        if date in market_data:
            daily_market = market_data[date]
            if stock_code in daily_market.index:
                indicator_records.append(daily_market.loc[stock_code].to_dict())
            else:
                print(f"download_all_stocks_large_fund_net_inflow: {stock_code} 在 {date} 的指标download_all_stocks_large_fund_net_inflow")
                indicator_records.append({col: None for col in daily_market.columns})
        else:
            print(f"download_all_stocks_large_fund_net_inflow: 无 {date} 的市场数据")
            indicator_records.append({})

    df_indicators = pd.DataFrame(indicator_records)
    df_merged = pd.concat([df_stock.reset_index(drop=True), df_indicators.reset_index(drop=True)], axis=1)
    df_merged.to_csv(os.path.join(output_dir, f"{stock_code}_merged.csv"), index=False)
    print(f"合并完成: {stock_code}")


def merge_stock_with_market_indicators(
    stock_data_dir: str,
    market_indicator_dir: str,
    output_dir: str,
    stock_code_column: str = "stock_code",
    date_column: str = "date",
    indicator_columns: Optional[List[str]] = None,
    max_workers: int = 4
) -> None:
    """
    主函数：将每日市场指标数据合并到所有个股的日K数据中，并支持多线程处理。

    参数:
        stock_data_dir (str): 个股日K数据目录路径。
        market_indicator_dir (str): 市场指标文件目录路径。
        output_dir (str): 合并后的输出文件路径。
        stock_code_column (str): 市场指标中股票代码字段名。
        date_column (str): 日期字段名。
        indicator_columns (List[str] | None): 指定要合并的指标列。
        max_workers (int): 最大并发线程数。
    """
    os.makedirs(output_dir, exist_ok=True)
    print("正在加载市场数据...")
    market_data = load_market_data(
        market_indicator_dir,
        stock_code_column=stock_code_column,
        indicator_columns=indicator_columns
    )

    stock_files = glob(os.path.join(stock_data_dir, "*.csv"))
    print(f"准备处理 {len(stock_files)} 只股票...")

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for stock_file in stock_files:
            executor.submit(
                merge_single_stock,
                stock_file=stock_file,
                market_data=market_data,
                output_dir=output_dir,
                stock_code_column=stock_code_column,
                date_column=date_column
            )

    print("全部股票处理完成！")


# 示例入口
if __name__ == "__main__":
    merge_stock_with_market_indicators(
        stock_data_dir="./stock_daily_k",
        market_indicator_dir="./market_indicators",
        output_dir="./merged_output",
        indicator_columns=["indicator1", "indicator2"],  # 可为空表示合并全部
        max_workers=6
    )

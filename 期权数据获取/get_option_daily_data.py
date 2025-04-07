import os, time
import pandas as pd
from typing import List
from utils.util import get_tushare_pro, get_trading_days_in_range
from utils.file_utils import save_dataframe_to_csv

def get_option_daily_data(start_date: str, end_date: str, output_dir: str) -> None:
    """
    获取期权每日数据
    https://tushare.pro/document/2?doc_id=159
    需要至少2000积分

    该函数通过 tushare 接口获取指定日期区间内的交易日（仅开市日期），
    然后依次调用期权数据接口（pro.opt_daily）下载各交易日数据，
    对部分字段进行重命名后保存到指定目录。
    
    参数:
        :param start_date: 数据起始日期，格式为 %Y%m%d，例如 '20220101'
        :param end_date: 数据结束日期，格式为 %Y%m%d，例如 '20231231'
        :param output_dir: 数据保存的目录，例如 '期权数据'
    
    返回:
        None

    说明:
        对于每个交易日的数据下载，如果发生异常将会无限重试，直到数据成功下载后才继续下一个日期。
    """
    pro = get_tushare_pro()
    
    # 获取指定区间内的交易日列表（仅保留开市日期）
    trade_date_list: List[str] = get_trading_days_in_range(start_date, end_date)
    
    # 定义字段重命名映射
    new_column_names = {
        'ts_code': 'TS代码',
        'trade_date': '交易日期',
        'exchange': '交易市场',
        'pre_settle': '昨结算价',
        'pre_close': '前收盘价',
        'open': '开盘价',
        'high': '最高价',
        'low': '最低价',
        'close': '收盘价',
        'settle': '结算价',
        'vol': '成交量(手)',
        'amount': '成交金额(万元)',
        'oi': '持仓量(手)'
    }
    
    # 遍历每个交易日下载期权数据
    for trade_date in trade_date_list:
        while True:
            try:
                df: pd.DataFrame = pro.opt_daily(trade_date=trade_date)
                df = df.rename(columns=new_column_names)
                output_file: str = os.path.join(output_dir, f"{trade_date}.csv")
                save_dataframe_to_csv(df, output_file)
                print(f"Finished downloading option data for {trade_date}")
                break  # 成功下载后退出无限重试循环，继续下一个日期
            except Exception as e:
                print(f"Error on {trade_date}: {e}. Retrying in 15 seconds...")
                time.sleep(15)
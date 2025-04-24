import os
import time
import akshare as ak
from utils.file_utils import save_dataframe_to_csv, save_to_stock_code_csv
from typing import Optional
from utils.util import get_tushare_pro, get_all_A_stocks_code, get_all_concept_code_east, get_all_industry_code_east
import pandas as pd
import tushare as ts
import requests, json
import adata

"""
本文件下载股票数据
"""

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))  # 获取当前文件所在目录

def downnload_all_stock_codes_from_tushare():
    """
    下载所有股票代码（不包括京股）。
    
    调用 tushare 的 stock_basic 接口获取所有上市股票的基本信息，由于接口限制1小时获取一次，所以直接改函数直接保存为文件
    包括股票代码、名称、上市时间和退市时间；然后过滤掉股票代码以 ".BJ" 结尾的记录，
    以排除京股数据。
    
    Returns:
        pd.DataFrame: 包含 '股票代码', '名称', '上市时间', '退市时间' 的 DataFrame，
                      已过滤掉京股数据。
    """
    pro = get_tushare_pro() 
    stock_df = pro.stock_basic(exchange='', list_status='L', fields='ts_code,name,list_date,delist_date')
    stock_df.columns = ['股票代码', '名称', '上市时间', '退市时间']
    
    current_dir = os.path.dirname(os.path.abspath(__file__))  # 获取当前文件所在目录
    output_dir = os.path.join(current_dir, 'data', '全市场股票列表_tushare')
    output_file = os.path.join(output_dir, f"all_stock_from_tushare.csv")
    save_dataframe_to_csv(stock_df, output_file)

def get_all_stock_codes_from_tushare():
    """
    获取所有股票代码，过滤掉股票代码以 ".BJ" 结尾的记录（京股）
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))  # 获取当前文件所在目录
    try:
        stock_df = pd.read_csv(os.path.join(current_dir, 'data', '全市场股票列表_tushare', f"all_stock_from_tushare.csv"))
    except FileNotFoundError:
        print("未找到文件，请执行 downnload_all_stock_codes_from_tushare 函数")
        raise FileNotFoundError("未找到文件，请执行 downnload_all_stock_codes_from_tushare 函数")
    if stock_df.empty:
        print("all_stock_from_tushare.csv 文件为空，请检查文件路径或重新执行 downnload_all_stock_codes_from_tushare 函数")
        raise ValueError("all_stock_from_tushare.csv 文件为空，请检查文件路径或重新执行 downnload_all_stock_codes_from_tushare 函数")
    stock_df = stock_df[~stock_df['股票代码'].str.endswith('.BJ')]
    return stock_df

def get_all_stock_codes_from_akshare():
    """
    获取所有股票代码，除了京股
    """
    stock_df = ak.stock_zh_a_spot_em() # 获取所有沪深京所有的股票代码
    stock_df = stock_df[~stock_df["代码"].str.startswith("8")]
    return stock_df

def download_stock_daily_data_akshare(start_date: str, end_date: str, output_dir: str) -> None:
    """
    下载股票日K数据（前复权），使用 akshare 接口。
    
    参数:
        :param start_date: 开始日期，格式为 %Y%m%d
        :param end_date: 结束日期，格式为 %Y%m%d
        :param output_dir: 数据保存的目录，例如 '股票日K_qfq'
        :return: None

    说明:
        对于每只股票，如果下载过程中发生异常，则会无限重试，直到成功下载数据。
    """
    stock_df: pd.DataFrame = get_all_stock_codes_from_akshare()
    
    for _, row in stock_df.iterrows():
        code = row['代码'].split('.')[0]
        while True:
            try:
                data: pd.DataFrame = ak.stock_zh_a_hist(
                    symbol=code, 
                    period="daily", 
                    start_date=start_date, 
                    end_date=end_date, 
                    adjust="qfq"
                )
                filepath = os.path.join(output_dir, f"{code}.csv")
                save_dataframe_to_csv(data, filepath)
                print(f"{code} 下载完成")
                break  # 成功下载后退出无限重试循环
            except Exception as e:
                print(f"{code} 下载错误: {e}，稍后重试")
                time.sleep(15)
        time.sleep(1) # 非tushare 接口，需要时间间隔

def download_stock_daily_data_tushare(start_date: str, end_date: str, output_dir: str):
    """
    下载股票日K数据（前复权），使用 tushare 接口。
    若 stock_df 为 None，则调用 tushare 获取所有上市股票，否则使用传入的股票列表。
    :param start_date: 开始日期，格式为 %Y%m%d
    :param end_date: 结束日期，格式为 %Y%m%d
    :param output_dir: 输出目录
    """
    stock_df = get_all_stock_codes_from_tushare()
    pro = get_tushare_pro()
    for _, row in stock_df.iterrows():
        stock_code = row['股票代码']
        while True:
            try:
                # 尝试下载股票日K数据（前复权）
                # 股票代码, 交易日期, 开盘价, 最高价, 最低价, 收盘价, 前收盘, 涨跌额, 涨跌幅, 成交量, 换手率
                data = ts.pro_bar(ts_code=stock_code, adj='qfq', start_date=start_date, end_date=end_date)[[
                    'ts_code', 'trade_date', 'open', 'high', 'low', 'close', 'pre_close', 'change', 'pct_chg', 'vol', 'amount'
                ]]
                if data.empty:
                    raise ValueError("Empty data received")
                # 成功获取数据后跳出重试循环
                break
            except Exception as e:
                print(f"Error downloading data for {stock_code}: {e}. Retrying...")
                time.sleep(15)

        filepath = os.path.join(output_dir, f"{stock_code.split('.')[0]}.csv")
        save_dataframe_to_csv(data, filepath)
        print(f"{stock_code} 下载完成")


def download_downup_data(start_date: str, end_date: str, output_dir: str) -> None:
    """
    下载每日涨跌停数据（需要5000积分才能下载）。
    文档地址：https://tushare.pro/document/2?doc_id=298

    参数:
        :param start_date: 开始日期，格式为 %Y%m%d
        :param end_date: 结束日期，格式为 %Y%m%d
        :param output_dir: 数据保存的目录，例：'涨跌停列表'
    
    注意: 本函数内部调用 get_tushare_pro() 初始化 tushare 接口，
          并使用 get_all_stock_codes_from_tushare() 获取所有股票代码。
    """
    pro = get_tushare_pro()
    stock_df: pd.DataFrame = get_all_stock_codes_from_tushare()
    
    for _, row in stock_df.iterrows():
        stock_code = row['股票代码']
        while True:
            try:
                # 获取指定股票的涨跌停数据，并选取需要的字段
                limit_data = pro.limit_list_d(ts_code=stock_code, start_date=start_date, end_date=end_date)[[
                    'trade_date', 'ts_code', 'name', 'float_mv', 'total_mv', 'fd_amount',
                    'first_time', 'last_time', 'open_times', 'up_stat', 'limit_times', 'limit'
                ]]
                
                # 重命名列，方便阅读
                limit_data = limit_data.rename(columns={
                    'trade_date': '日期',
                    'ts_code': '股票代码',
                    'name': '股票名称',
                    'float_mv': '流通市值',
                    'total_mv': '总市值',
                    'fd_amount': '封盘金额',
                    'first_time': '首次封板时间',
                    'last_time': '最后封板时间',
                    'open_times': '炸板次数',
                    'up_stat': '涨停统计(N/T T天有N次涨停)',
                    'limit_times': '连板次数',
                    'limit': '涨停类型(D跌停U涨停Z炸板)',
                })
                break  # 成功下载后跳出无限重试循环
            except Exception as e:
                print(f"{stock_code} ----- {e}. Retrying...")
                time.sleep(5)
        # 拼接文件名并保存 CSV
        output_file = os.path.join(output_dir, f"{stock_code.split('.')[0]}.csv")
        save_dataframe_to_csv(limit_data, output_file)
        print(f"Finished downloading data for {stock_code}")


def download_daily_stock_indicators(start_date: str, end_date: str, output_dir: str) -> None:
    """
    下载每日股票指标数据，2000积分，包含股票每日的流动市值等
    文档地址：https://tushare.pro/document/2?doc_id=32
    参数:
        :param start_date: 开始日期，格式为 %Y%m%d
        :param end_date: 结束日期，格式为 %Y%m%d
        :param output_dir: 数据保存的目录，默认为 '每日指标'
    """
    pro = get_tushare_pro()
    
    # 获取交易日历，只保留开市日期，按日期降序排序
    stock_df: pd.DataFrame = get_all_stock_codes_from_tushare()
    
    for _, row in stock_df.iterrows():
        stock = row['股票代码']
        while True:
            try:
                # TS股票代码, 交易日期, 量比, 总市值 （万元）, 流通市值（万元）
                data: pd.DataFrame = pro.daily_basic(ts_code=stock, start_date=start_date, end_date=end_date)[[
                    'ts_code', 'trade_date', 'volume_ratio', 'total_mv', 'circ_mv'
                ]]
                break  # 成功后跳出无限重试循环
            except Exception as e:
                print(f"{stock} ----- {e}. Retrying...")
                time.sleep(15)
        output_file = os.path.join(output_dir, f"{stock.split('.')[0]}.csv")
        save_dataframe_to_csv(data, output_file)
        print(f"Finished downloading daily stock indicators for {data}")


def download_stock_limit_price(start_date: str, end_date: str, output_dir: str) -> None:
    """
    获取涨停、跌停价格数据，并将结果保存为 CSV 文件。
    
    接口文档：https://tushare.pro/document/2?doc_id=183
    2000积分可调取

    参数:
        :param start_date: 开始日期，格式为 %Y%m%d
        :param end_date: 结束日期，格式为 %Y%m%d
        :param output_dir: 数据保存的目录，例如 '股票涨跌停数据'
    
    说明:
        对于每只股票，如果数据下载过程中出现异常，则会无限重试，直到成功下载数据。
    """
    pro = get_tushare_pro()
    stock_df: pd.DataFrame = get_all_stock_codes_from_tushare()
    
    for _, row in stock_df.iterrows():
        stock_code: str = row['股票代码']
        while True:
            try:
                # 交易日期, TS股票代码, 昨日收盘价, 涨停价, 跌停价
                limit_price: pd.DataFrame = pro.stk_limit(ts_code=stock_code, start_date=start_date, end_date=end_date)[[
                    'trade_date', 'ts_code', 'pre_close', 'up_limit', 'down_limit'
                ]]
                break  # 成功下载后跳出无限重试循环
            except Exception as e:
                print(f"{stock_code} ----- {e}. Retrying...")
                time.sleep(5)
        
        # 拼接文件名并保存 CSV 文件
        output_file: str = os.path.join(output_dir, f"{stock_code.split('.')[0]}.csv")
        save_dataframe_to_csv(limit_price, output_file)
        print(f"Finished downloading data for {stock_code}")

@get_all_A_stocks_code
@save_to_stock_code_csv(os.path.join(CURRENT_DIR, 'data', '股票集合竞价数据'))
def download_all_stocks_acution_vol(stock_code: str):
    """
    下载全量股票的竞价数据
    """
    url = 'https://apphis.longhuvip.com/w1/api/index.php'
    headers = {
        'Host': 'apphis.longhuvip.com',
        'Content-Type': 'application/x-www-form-urlencoded; charset=utf-8',
        'Connection': 'keep-alive',
        'Accept': '*/*',
        'User-Agent': 'lhb/5.18.9 (com.kaipanla.www; build:0; iOS 18.4.0) Alamofire/4.9.1',
        'Accept-Language': 'zh-Hans-CN;q=1.0',
        'Accept-Encoding': 'gzip;q=1.0, compress;q=0.5'
    }
    data = {
        'Index': '0',
        'PhoneOSNew': '2',
        'StockID': stock_code,
        'Token': 'db15808d141e7c27017248aaf19ccd81',
        'Type': 'd',
        'UserID': '1929052',
        'VerSion': '5.18.0.9',
        'a': 'GetBidVolKLine',
        'apiv': 'w39',
        'c': 'StockLineData',
        'st': '1000'
    }

    response = requests.post(url, headers=headers, data=data)
    json_data = response.json()

    # 自动提取能组成 DataFrame 的字段
    df = pd.DataFrame(json_data)
    df = df[['ZJJE', 'Vol', 'Date', 'ttag']]
    rename_map = {
        "ZJJE": "竞价主力净额",
        "Vol": "竞价成交额",
        "Date": "datetime",
        "ttag": "竞价占昨日全天成交比",
    }
    df.rename(columns=rename_map, inplace=True)
    return df

@get_all_A_stocks_code
@save_to_stock_code_csv(os.path.join(CURRENT_DIR, 'data', '股票大单净额'))
def download_all_stocks_large_fund_net_inflow(stock_code: str):
    """
    下载a股全量大单资金净额
    """
    url = 'https://apphis.longhuvip.com/w1/api/index.php'
    headers = {
        'Host': 'apphis.longhuvip.com',
        'Content-Type': 'application/x-www-form-urlencoded; charset=utf-8',
        'Connection': 'keep-alive',
        'Accept': '*/*',
        'User-Agent': 'lhb/5.18.9 (com.kaipanla.www; build:0; iOS 18.4.0) Alamofire/4.9.1',
        'Accept-Language': 'zh-Hans-CN;q=1.0',
        'Accept-Encoding': 'gzip;q=1.0, compress;q=0.5'
    }
    data = {
        'Index': '0',
        'PhoneOSNew': '2',
        'StockID': stock_code,
        'Token': 'db15808d141e7c27017248aaf19ccd81',
        'Type': 'd',
        'UserID': '1929052',
        'VerSion': '5.18.0.9',
        'a': 'GetDaDanKLine2New',
        'apiv': 'w39',
        'c': 'StockLineData',
        'st': '1000'
    }
    response = requests.post(url, headers=headers, data=data)
    json_data = response.json()
    df = pd.DataFrame(json_data)
    df = df[['Date', 'DDJE']]
    rename_map = {
        "Date": "datetime",
        "DDJE": "大单净额",
    }
    df.rename(columns=rename_map, inplace=True)
    return df

@get_all_concept_code_east
@save_to_stock_code_csv(os.path.join(CURRENT_DIR, 'data', '东方财富行业日K'))
def download_all_east_concept_data(concept_code: str):
    """
    下载东方财富概念日K数据
    """
    df = adata.stock.market.get_market_concept_east(concept_code)
    return df

@get_all_industry_code_east
@save_to_stock_code_csv(os.path.join(CURRENT_DIR, 'data', '东方财富行概念K'))
def download_all_east_industry_data(industry_code: str):
    """
    下载东方财富行业日K数据
    """
    df = adata.stock.market.get_market_concept_east(industry_code)
    return df


if __name__ == "__main__":

    # 获取大单净额
    download_all_stocks_large_fund_net_inflow('301000')

    # 获取集合竞价数据
    download_all_stocks_acution_vol('301000')

    current_dir = os.path.dirname(os.path.abspath(__file__))  # 获取当前文件所在目录

    # 下载所有股票列表form tushare，该接口一小时只能使用一次，所以先下载到本地，再读取
    downnload_all_stock_codes_from_tushare()
    
    # 获取所有股票列表
    stock_df = get_all_stock_codes_from_tushare()

    # 下载股票日K数据from tushare
    download_stock_daily_data_tushare("20230101", "20230105", os.path.join(current_dir, 'data', "股票日K数据"))

    # 下载每日股票指标数据
    download_daily_stock_indicators("2023-01-01", "2023-01-05", os.path.join(current_dir, 'data', "每日指标"))

    # 下载每日涨跌停数据
    download_downup_data("1997-01-01", "2023-01-05", os.path.join(current_dir, 'data', "股票涨跌停数据"))

    # 下载股票日K数据 from akshare
    download_stock_daily_data_akshare("20230101", "20230105", os.path.join(current_dir, 'data', "股票日K数据"))
    
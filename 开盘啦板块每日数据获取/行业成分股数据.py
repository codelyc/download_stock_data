"""
获取每日每个板块的个股表现情况
"""
import os
import time
from datetime import datetime, timedelta
from typing import List, Any

import pandas_market_calendars as mcal
import pandas as pd
import requests
import json
import urllib3

from utils.file_utils import save_dataframe_to_csv

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def get_bankua(url: str, headers: dict, coordinates_date: int, idx: int, stock_code: str) -> list[Any]:
    """
        通过url获取数据
        :param stock_code:
        :param idx:
        :param coordinates_date:
        :param headers:
        :param url:
        :return:
        """
    # token需要更新才能获取到竞价信息
    datas = {"Order": "1", "TSZB": "0", "a": "ZhiShuStockList_W8", "st": "30", "c": "ZhiShuRanking", "PhoneOSNew": "1",
             'RStart': '0925',"old": "1", "DeviceID": "b9dedebb-f6cc-3f6d-b15a-5e0ba85b752f", "VerSion": "5.16.0.0", "IsZZ": "0",
             "Token": "b959b665c3b0b37ef36cfdcc21a92bdf", "Index": str(idx), "Date": coordinates_date, "apiv": "w38",
             "Type": "1", "IsKZZType": "0", "UserID": "1929052", "PlateID": stock_code, "TSZB_Type": "0","REnd": "1500",
             "filterType": "0"}

    try:
        response = requests.post(url, data=datas, headers=headers, verify=False)
        response.raise_for_status()  # 如果响应状态码不是 200，会抛出 HTTPError
        response.encoding = response.apparent_encoding
        data = json.loads(response.text)  # 可能会抛出 JSONDecodeError
        return data['list']

    except Exception as e:
        # 捕获所有异常
        print(f"发生错误: {e}")
        return []  # 返回空列表，表示发生了错误


def request_bankua(coordinates_date: int, stock_code: str) -> list[Any]:
    """
    请求数据接口，发生异常时停止请求
    :param coordinates_date:
    :param stock_code:
    :return:
    """
    url = 'https://apphis.longhuvip.com/w1/api/index.php'
    headers = {
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 7.1.2; SM-G9810 Build/QP1A.190711.020)",
        "Host": "apphis.longhuvip.com",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip"
    }
    all_data = []
    index = 0
    data = []
    once_tag = 0
    while len(data) != 0 or once_tag == 0:
        once_tag = 1
        index += len(data)
        data = get_bankua(url, headers, coordinates_date, index, stock_code)
        if len(data) != 0:
            all_data.extend(data)
            time.sleep(1)
    return all_data


def get_trading_days_in_range(start_time: str, end_time: str) -> list[str]:
    """
    获取上海证券交易所的交易日历（A股）
    :param start_time: str %Y%m%d
    :param end_time: str %Y%m%d
    :return:
    """
    # 获取上海证券交易所的交易日历（A股）
    shse = mcal.get_calendar('SSE')

    # 获取指定日期范围内的所有交易日
    schedule = shse.valid_days(start_date=pd.Timestamp(start_time), end_date=pd.Timestamp(end_time))

    # 将交易日转换为 'YYYYMMDD' 格式的字符串
    formatted_trading_days = schedule.strftime('%Y%m%d').tolist()

    # 返回格式化后的交易日列表
    return formatted_trading_days

def process_data(data: list[Any]) -> pd.DataFrame:
    """
    数据处理，将请求的数据存储到文件中
    :param data:
    :return:
    """
    # 先将原始数据转换为 DataFrame，只有前9列赋予列名，其余列不赋值列名
    df = pd.DataFrame(data)
    # 定义你关心的列索引
    columns_to_select = [0, 1, 34, 35, 36, 5, 13,6, 23, 13, 11, 12, 4, 20, 7, 10, 21, 50]
    # 选择特定列，并赋予列名
    df_processed = df.iloc[:, columns_to_select]
    df_processed.columns = ['股票代码', '股票名称', '竞价量比', '竞价金额', '竞价涨幅%',
                            '价格', '净额','涨幅%', '板上信息', '主力净额', '主力买', '主力卖',
                            '所属板块', '区间涨幅%', '成交额', '实际流通', '量比', '300w大单净额']
    return df_processed

def get_all_filed_stock_data(field_directory: str) -> list[str]:
    # 读取文件
    df = pd.read_csv(field_directory)  # 替换为您的文件路径

    # 获取第一列的所有数据，并确保转换为字符串类型，最后转为字符串数组
    first_column_data = df.iloc[:, 0].astype(str).to_numpy()
    return first_column_data


def get_industry_components_data(start_date: str, end_date: str, output_dir: str, snapshot_file: str) -> None:
    """
    获取板块成分股数据，并保存为 CSV 文件。

    该函数通过 get_trading_days_in_range 获取指定日期区间内的交易日（仅开市日期），
    然后遍历每个交易日和每个板块（行业）代码，调用 request_bankua 请求数据，
    如果请求数据为空或出现异常，则无限重试直到成功获取数据，
    对获取到的数据调用 process_data 进行处理后，保存到指定输出目录下，
    文件路径格式为：{output_dir}/{交易日期}/{板块代码}.csv。

    参数:
        :param start_date: 开始日期，格式为 'YYYYMMDD'，例如 '20240212'
        :param end_date: 结束日期，格式为 'YYYYMMDD'，例如 '20240215'
        :param output_dir: 数据保存的主目录（例如 '板块成分股数据'）
        :param snapshot_file: 用于获取市场当天有哪些行业数据的快照文件
    返回:
        None
    """
    # 获取指定日期区间内的交易日列表
    trading_days: List[str] = get_trading_days_in_range(start_date, end_date)
    
    # 获取所有板块（行业）代码
    industry_codes = get_all_filed_stock_data(snapshot_file)
    
    for trade_date in trading_days:
        print(f"请求数据：{trade_date}")
        # 构建交易日对应的输出目录，并确保目录存在
        date_dir = os.path.join(output_dir, trade_date)
        
        # 遍历所有板块代码
        for industry_code in industry_codes:
            # 无限重试，直到获取到非空数据
            while True:
                try:
                    raw_data = request_bankua(int(trade_date), industry_code)
                    if raw_data and len(raw_data) != 0:
                        break
                except Exception as e:
                    print(f"请求 {trade_date} 的 {industry_code} 数据发生错误: {e}. 重试中...")
                    time.sleep(1)
            processed_data = process_data(raw_data)
            file_path = os.path.join(date_dir, f"{industry_code}.csv")
            save_dataframe_to_csv(processed_data, file_path)


if __name__ == '__main__':
    start_date = '20230610'
    end_date = '20250210'
    output_dir = f'./data/行业成分个股数据'
    snapshot_file = f'./data/行业当天数据快照数据/20250211.csv' 
    get_industry_components_data(start_date, end_date, output_dir, snapshot_file)

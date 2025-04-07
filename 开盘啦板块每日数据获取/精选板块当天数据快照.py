import os
import time
from datetime import datetime, timedelta
from typing import Any

import pandas as pd
import requests
import json
import urllib3
from utils.util import get_trading_days_in_range
from utils.file_utils import save_dataframe_to_csv

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def get_bankua(url: str, headers: dict, coordinates_date: int, rEnd: str, idx: int) -> list[Any]:
    """
    请求数据接口
    :param url:
    :param headers:
    :param coordinates_date:
    :param rEnd:
    :param idx:
    :return:
    """
    # 需多次请求数据才能返回完整数据
    datas = {'Order': '1', 'st': '30', 'a': 'RealRankingInfo', 'c': 'ZhiShuRanking', 'PhoneOSNew': '1',
             'RStart': '0925', 'DeviceID': 'b9dedebb-f6cc-3f6d-b15a-5e0ba85b752f', 'VerSion': '5.16.0.0',
             'Index': str(idx), 'Date': coordinates_date, 'REnd': rEnd, 'apiv': 'w38', 'Type': '1', 'ZSType': '7'}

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


def request_bankua(coordinates_date: int, rEnd: str) -> list[Any]:
    """
    请求数据接口，发生异常时停止请求
    :param coordinates_date:
    :param rEnd:
    :return:
    """
    url = 'https://apphis.longhuvip.com/w1/api/index.php'
    headers = {'User-Agent': 'Dalvik/2.1.0 (Linux; U; Android 5.1.1; SM-N976N Build/QP1A.190711.020)'}
    all_data = []
    index = 0
    data = []
    once_tag = 0
    while len(data) != 0 or once_tag == 0:
        once_tag = 1
        index += len(data)
        data = get_bankua(url, headers, coordinates_date, rEnd, index)
        if len(data) != 0:
            all_data.extend(data)
            time.sleep(0.5)
    return all_data

def process_data(data: list) -> pd.DataFrame:
    """
    数据处理，将请求的数据存储到文件中
    :param data:
    :return:
    """
    # 先将原始数据转换为 DataFrame，只有前9列赋予列名，其余列不赋值列名
    df = pd.DataFrame(data)
    # 定义你关心的列索引
    columns_to_select = [0, 1, 2, 3, 6, 5, 7, 8, 9, 10, 12]
    # 选择特定列，并赋予列名
    df_processed = df.iloc[:, columns_to_select]
    df_processed.columns = ['股票代码', '板块名称', '当前强度', '当前涨幅', '净额', '成交额',
                            '主力买', '主力卖', '量比', '流通市值', '300w大单净额']
    return df_processed

def get_hot_board_snapshot(start_date: str, end_date: str, output_dir: str) -> None:
    """
    获取精选板块快照数据，并保存为 CSV 文件。

    该函数通过 get_trading_days_in_range 获取指定日期区间内的交易日，
    然后对于每个交易日，分别以多个时间点（例如 '0930' 和 '1500'）请求数据，
    对请求到的数据调用 process_data 进行处理，接着对各时间点的数据（除关键字段外）
    添加时间点后缀，并按关键字段（'股票代码', '板块名称'）逐步外连接合并，
    最终将合并后的数据保存到 ./data/精选板块 目录下，文件名为交易日。

    参数:
        :param start_date: 开始日期，格式为 'YYYYMMDD'，例如 '20240212'
        :param end_date: 结束日期，格式为 'YYYYMMDD'，例如 '20240215'
    返回:
        None
    """
    # 获取指定区间内的交易日列表
    trading_days = get_trading_days_in_range(start_date, end_date)
    
    # 要请求的时间点列表
    time_points = ['0930', '1500']
    # 关键字段，用于后续合并
    key_cols = ['股票代码', '板块名称']
    
    for trade_date in trading_days:
        print(f"请求数据：{trade_date}")
        data_dict = {}
        # 遍历所有时间点，采用无限重试直至成功获取非空数据
        for tp in time_points:
            while True:
                try:
                    raw_data = request_bankua(int(trade_date), tp)
                    if not raw_data or len(raw_data) == 0:
                        print(f"No data returned for {trade_date} at {tp}. Retrying in 5 seconds...")
                        time.sleep(5)
                        continue
                    processed = process_data(raw_data)
                    data_dict[tp] = processed
                    break  # 成功获取后退出重试循环
                except Exception as e:
                    print(f"Error on {trade_date} at {tp}: {e}. Retrying in 5 seconds...")
                    time.sleep(5)
        
        # 迭代合并所有时间点数据
        merged_data = None
        for tp in time_points:
            if tp in data_dict:
                df_tp = data_dict[tp]
                # 为避免非关键字段重名，对每个时间点的数据除关键字段外添加后缀
                rename_map = {col: f"{col}_{tp}" for col in df_tp.columns if col not in key_cols}
                df_tp = df_tp.rename(columns=rename_map)
                if merged_data is None:
                    merged_data = df_tp
                else:
                    merged_data = pd.merge(merged_data, df_tp, on=key_cols, how='outer')
        
        if merged_data is not None:
            file_path = os.path.join(output_dir, f"{trade_date}.csv")
            save_dataframe_to_csv(merged_data, file_path)
            print(f"Finished downloading hot board snapshot for {trade_date}")


if __name__ == '__main__':

    start_date = '20230601'
    end_date = '20250210'
    get_hot_board_snapshot(start_date, end_date, output_dir=f'./data/精选板块当天数据快照')

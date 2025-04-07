"""
获取每日板表现详细数据
"""
import time
from datetime import datetime, timedelta
from typing import Any
import pandas as pd
import requests
import json, os
from typing import List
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
             'RStart': '0925', 'DeviceID': 'ffffffff-d151-c2cd-0000-00002cd5753b', 'VerSion': '5.14.0.0',
             'Index': str(idx), 'Date': coordinates_date, 'REnd': rEnd, 'apiv': 'w36', 'Type': '-4', 'ZSType': '4'}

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
    columns_to_select = [0, 1, 3, 6, 5, 7, 8, 9, 10]
    # 选择特定列，并赋予列名
    df_processed = df.iloc[:, columns_to_select]
    df_processed.columns = ['股票代码', '板块名称', '当前涨幅', '净额', '成交额',
                            '主力买', '主力卖', '量比', '流通市值']
    return df_processed

def download_industry_snapshot(start_date: str, end_date: str, output_dir: str) -> None:
    """
    获取行业当天数据快照，并保存为 CSV 文件。
    
    该函数通过 get_trading_days_in_range 获取指定日期区间内的交易日（仅开市日期），
    然后对于每个交易日，分别以两个时间点（'0930' 和 '1500'）请求数据，
    对请求到的数据调用 process_data 进行处理，最终将两个时间点的数据进行合并后保存为 CSV 文件。
    
    参数:
        :param start_date: 开始日期，格式为 'YYYYMMDD'，例如 '20240212'
        :param end_date: 结束日期，格式为 'YYYYMMDD'，例如 '20240215'
    
    返回:
        None
    
    说明:
        对于每个交易日内的每个时间点（'0930' 和 '1500'），如果请求数据时出现异常，
        则会无限重试直到成功获取数据；如果返回数据为空，则跳过该时间点的数据处理。
    """
    # 获取指定区间内的交易日列表（仅开市日期）
    date_range: List[str] = get_trading_days_in_range(start_date, end_date)
    
    # 要请求的时间点列表
    time_points = ['0930', '1500']
    
    for date in date_range:
        print(f"请求数据：{date}")
        # 用于存储各时间点处理后的数据
        data_dict = {}
        for t_point in time_points:
            # 对每个时间点采用无限重试
            while True:
                try:
                    # 请求数据（这里假设 request_bankua 接口接收日期（int）和时间点参数）
                    raw_data = request_bankua(int(date), t_point)
                    # 如果返回数据为空，则不再重试，直接跳出循环（可根据需要修改）
                    if not raw_data or len(raw_data) == 0:
                        print(f"No data returned for {date} at {t_point}")
                        break
                    processed = process_data(raw_data)
                    data_dict[t_point] = processed
                    break  # 成功后退出无限重试循环
                except Exception as e:
                    print(f"Error on {date} at {t_point}: {e}. Retrying in 5 seconds...")
                    time.sleep(5)
        key_cols = ['股票代码', '板块名称']
        merged_data = None
        for tp in time_points:
            # 如果该时间点数据存在，则对非关键字段加上后缀
            if tp in data_dict:
                df = data_dict[tp]
                rename_map = {col: f"{col}_{tp}" for col in df.columns if col not in key_cols}
                df = df.rename(columns=rename_map)
                if merged_data is None:
                    merged_data = df
                else:
                    merged_data = pd.merge(merged_data, df, on=key_cols, how='outer')
        
        # 保存合并后的数据为 CSV 文件，文件名为交易日期
        file_path = os.path.join(output_dir, f"{date}.csv")
        save_dataframe_to_csv(merged_data, file_path)
        print(f"Finished downloading industry snapshot for {date}")


if __name__ == '__main__':
    start_date = '20230610'
    end_date = '20250210'
    download_industry_snapshot(start_date, end_date, './data/行业当天数据快照数据/')

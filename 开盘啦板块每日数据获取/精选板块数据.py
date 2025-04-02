import os
import time
from datetime import datetime, timedelta
from typing import Any

import pandas as pd
import requests
import json
import urllib3
from utils.util import add_temp_to_filename, get_trading_days_in_range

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


def get_field_data(start_date: str, end_date: str) -> None:
    """
        获取板块成数据
        start_date (str): 开始日期，格式为 'YYYYMMDD'，例如 '20240212'。
        end_date (str): 结束日期，格式为 'YYYYMMDD'，例如 '20240215'。
    """
    date_range = get_trading_days_in_range(start_date, end_date)
    os.makedirs(f'./data/精选板块', exist_ok=True)
    rEnds = ['0930', '1500']
    for date in date_range:
        print(f"请求数据：{date}")
        merged_data_0930 = None
        merged_data_1500 = None
        for rEnd in rEnds:
            data = request_bankua(int(date), rEnd)
            if len(data) == 0:
                continue
            processed_data = process_data(data)
            # 分别处理0930和1500的数据
            if rEnd == '0930':
                merged_data_0930 = processed_data
            elif rEnd == '1500':
                merged_data_1500 = processed_data
        if merged_data_0930 is None and merged_data_1500 is None:
            continue
        merged_data = pd.merge(merged_data_0930, merged_data_1500, on=['股票代码', '板块名称'], how='outer',
                               suffixes=('_0930', '_1500'))
        file_name = add_temp_to_filename(f'./data/精选板块/{date}.csv')
        merged_data.to_csv(file_name, index=False, header=True, encoding='utf-8-sig')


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


if __name__ == '__main__':
    # 获取近两年的数据
    today = '20250210'
    # today = datetime.strptime('20240410', '%Y%m%d')
    two_years_ago = '20230601'
    get_field_data(two_years_ago, today)

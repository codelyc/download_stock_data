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

from utils.util import add_temp_to_filename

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


# start_date：开始时间  end_date： 结束时间
def get_field_data(start_date: str, end_date: str, directory: str, field_directory: str) -> None:
    """
        获取板块成分股数据
        start_date (str): 开始日期，格式为 'YYYYMMDD'，例如 '20240212'。
        end_date (str): 结束日期，格式为 'YYYYMMDD'，例如 '20240215'。
    """
    date_range = get_trading_days_in_range(start_date, end_date)
    # 获取所有板块数据
    all_stock_codes = get_all_filed_stock_data(field_directory)
    for date in date_range:
        print(f"请求数据：{date}")
        # 创建日期目录
        date_directory = f'{directory}/{date}'
        if not os.path.exists(date_directory):
            os.makedirs(date_directory)
        # 遍历所有板块
        for stock_code in all_stock_codes:
            data = request_bankua(int(date), stock_code)
            if len(data) == 0:
                continue
            processed_data = process_data(data)
            file_name = add_temp_to_filename(f'./{date_directory}/{stock_code}.csv')
            processed_data.to_csv(file_name, index=False, header=True, encoding='utf-8-sig')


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


if __name__ == '__main__':
    # 获取近两年的数据
    # "881163"
    # today = datetime.today()
    today = '20250210'
    # today = datetime.strptime('20240410', '%Y%m%d')
    two_years_ago = '20230610'
    date_directory = f'./data/板块个股数据'
    field_directory = f'./data/板块数据/20250211.csv'
    get_field_data(two_years_ago, today, date_directory, field_directory)

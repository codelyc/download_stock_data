"""
获取历史每天跌停数据
"""
import json
import os
import time
import pandas as pd
import requests
from datetime import datetime
import urllib3
from utils.util import get_trading_days_in_range
from utils.file_utils import add_temp_to_filename

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def send_post_request(url: str, date: str, idx: int) -> list:
    """
    发送请求
    :param url:
    :param date:
    :param idx:
    :return:
    """
    # 定义POST请求的参数
    data = {
        "Order": "1",
        "a": "HisDaBanList",
        "st": "30",
        "c": "HisHomeDingPan",
        "PhoneOSNew": "1",
        "DeviceID": "b9dedebb-f6cc-3f6d-b15a-5e0ba85b752f",
        "VerSion": "5.16.0.0",
        "Index": str(idx),
        "Is_st": "1",
        "PidType": "3",  # 使用你给的 PidType 参数
        "apiv": "w38",
        "Type": "6",  # 使用你给的 Type 参数
        "FilterMotherboard": "0",
        "Filter": "0",
        "FilterTIB": "0",
        "Day": date,  # 使用传入的日期
        "FilterGem": "0"
    }

    try:
        # 发送POST请求
        response = requests.post(url, data=data, verify=False)
        response.raise_for_status()  # 如果响应状态码不是 200，会抛出 HTTPError
        response.encoding = response.apparent_encoding
        data = json.loads(response.text)  # 可能会抛出 JSONDecodeError
        return data['list']
    except Exception as err:
        print(f"发生错误: {err}")
        return []  # 返回空列表，表示发生了错误


def request_limit_down_stock(coordinates_date: str) -> list:
    """
    请求跌停数据，多次请求直到发生异常
    :param coordinates_date:
    :return:
    """
    # 定义POST请求的URL
    url = "https://apphis.longhuvip.com/w1/api/index.php"
    all_data = []
    index = 0
    data = []
    once_tag = 0
    while len(data) != 0 or once_tag == 0:
        once_tag = 1
        index += len(data)
        data = send_post_request(url, coordinates_date, index)
        if len(data) != 0:
            all_data.extend(data)
            time.sleep(0.5)
    return all_data


def process_data(items, date) -> None:
    """
    数据处理，将请求的数据存储到文件中
    :param items:
    :param date:
    :return:
    """
    data = pd.DataFrame(items)
    if data.empty:
        return None
    # 删除第二列包含 "ST" 且第七列为 False 的行
    data = data[~(data[1].str.contains("ST", na=False))]
    # 初始化一个空的列表，用来存储新列的值
    new_column = []
    os.makedirs(f'./data/跌停股票', exist_ok=True)
    # 使用 iterrows() 迭代 DataFrame 的每一行
    for index, row in data.iterrows():
        # 在每一行里进行处理，这里假设我们要从第 7 列的数据（时间戳）生成一个新的时间格式
        timestamp = row[6]  # 假设第7列是时间戳
        formatted_time = time.strftime("%H:%M", time.localtime(timestamp))  # 格式化时间
        new_column.append(formatted_time)  # 添加到列表
    # 将新列添加到 DataFrame 中
    data['time'] = new_column
    # 使用 concat() 组合多个列，并给新列命名
    new_data = pd.concat([data[0], data[1], data['time'], data[8], data[11], data[12], data[13], data[14], data[15]],
                         axis=1)
    new_data.columns = ['股票代码', '股票名称', '跌停时间', '封单', '板块信息', '主力净额', '成交额', '换手率%',
                        '流通市值']
    # 重置索引，确保从0开始
    new_data.reset_index(drop=True, inplace=True)
    # 保存到CSV文件
    file_name = add_temp_to_filename(f'./data/跌停股票/{date}.csv')
    new_data.to_csv(file_name, index=False, header=True, encoding='utf-8-sig')


def main(start_date: str, end_date: str):
    """
        start_date (str): 开始日期，格式为 '%Y-%m-%d'，例如 '2024-02-12'。
        end_date (str): 结束日期，格式为 '%Y-%m-%d'，例如 '2024-02-15'。
    """
    date_range = get_trading_days_in_range(start_date, end_date)
    for date in date_range:
        response_text = request_limit_down_stock(date)
        process_data(response_text, date)
        print(date)


if __name__ == "__main__":
    # 示例：获取2025年2月10日的数据
    main("2023-01-12", "2025-02-19")
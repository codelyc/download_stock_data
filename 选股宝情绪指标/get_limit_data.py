"""
获取选股宝历史红盘家数，涨跌停个数情绪指标数据
"""
import time
import requests
import pandas as pd
from utils.util import get_trading_days_in_range, add_temp_to_filename


#https://flash-api.xuangubao.com.cn/api/market_indicator/line?fields=rise_count,fall_count&date=2025-02-18
def fetch_data_from_api(url: str) -> dict | None:
    """
    请求数据接口
    :param url:
    :return:
    """
    try:
        response = requests.get(url)
        response.raise_for_status()  # 如果请求失败，会抛出异常
        return response.json()  # 返回响应的JSON数据
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP错误发生: {http_err}")
        return None
    except requests.exceptions.RequestException as req_err:
        print(f"请求错误发生: {req_err}")
        return None


def process_response(response_data: dict, date: str, args: list) -> list:
    """
    数据处理，将请求的数据存储到文件中
    :param date:
    :param args:
    :param response_data:
    :return:
    """
    if 'data' in response_data:
        data = response_data['data']
        if isinstance(data, list) and len(data) > 0:
            try:
                last = data[-1]  # 返回最后一个数组元素
                down_count = last[args[1]]
                up_count = last[args[0]]
                return [date, up_count, down_count]
            except Exception as e:
                print(f"发生未知错误：{e}")
                return []
        else:
            print("data字段为空或不是列表")
            return []
    else:
        print("响应数据中没有data字段")
        return []


def save_to_csv(data, path, columns) -> None:
    """
    将数据存储为csv文件
    :param data:
    :param path:
    :param columns:
    :return:
    """
    # 将时间和股票代码的列表转换为 DataFrame
    result_df1 = pd.DataFrame(data, columns=columns)
    # 保存到CSV文件
    result_df1.to_csv(path, index=False, header=True, encoding='utf-8-sig')


def get_limit_stock_data(url: str, date: str, args: list) -> list:
    """
    获取上涨和下跌数据
    :param url:
    :param date:
    :param args:
    :return:
    """
    response_data = fetch_data_from_api(url)
    if response_data:
        last_data = process_response(response_data, date, args)
        if len(last_data) != 0:
            return last_data
        else:
            print("未找到有效数据")
    else:
        print("API请求失败")
    return []


def main(start_date: str, end_date: str) -> None:
    """
        获取上涨和下跌数据并存到文件中
        start_date (str): 开始日期，格式为 '%Y-%m-%d'，例如 '2024-02-12'。
        end_date (str): 结束日期，格式为 '%Y-%m-%d'，例如 '2024-02-15'。
    """
    date_range = get_trading_days_in_range(start_date, end_date)
    rise_and_fall = []
    limit = []
    for date in date_range:
        url1 = f"https://flash-api.xuangubao.com.cn/api/market_indicator/line?fields=limit_up_count,limit_down_count&date={date}"
        url2 = f"https://flash-api.xuangubao.com.cn/api/market_indicator/line?fields=rise_count,fall_count&date={date}"
        data1 = get_limit_stock_data(url1, date, ['limit_up_count', 'limit_down_count'])
        if len(data1) != 0:
            limit.append(data1)
        data2 = get_limit_stock_data(url2, date, ['rise_count', 'fall_count'])
        if len(data2) != 0:
            rise_and_fall.append(data2)
        print(date)
        time.sleep(0.5)
    file_name = add_temp_to_filename(r'./data/涨跌停/涨跌停数量.csv')
    file_name1 = add_temp_to_filename(r'./data/涨跌停/涨跌数量.csv')
    save_to_csv(limit, file_name, ['时间', '涨停数量', '跌停数量'])
    save_to_csv(rise_and_fall, file_name1, ['时间', '上涨数量', '下跌数量'])


if __name__ == "__main__":
    # 示例：获取2025年2月10日的数据
    main("2023-01-12", "2025-02-19")

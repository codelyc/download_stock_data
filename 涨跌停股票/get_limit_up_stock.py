"""
获取历史每天涨停数据
"""
import time
import pandas_market_calendars as mcal
import pandas as pd
import requests
import urllib3
from utils.util import get_trading_days_in_range
from utils.file_utils import add_temp_to_filename

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def get_up_limit_constituent_stocks(date, normal=True, uplimit=True):
    """
    请求数据接口
    :param date:
    :param normal:
    :param uplimit:
    :return:
    """
    # 设置请求 URL 和参数
    url = "https://flash-api.xuangubao.com.cn/api/surge_stock/stocks"
    params = {
        'date': date,
        'normal': str(normal).lower(),  # 将 True/False 转为字符串 'true'/'false'
        'uplimit': str(uplimit).lower()  # 将 True/False 转为字符串 'true'/'false'
    }

    # 发送 GET 请求
    response = requests.get(url, params=params, verify=False)

    # 检查请求是否成功
    if response.status_code == 200:
        try:
            # 提取 'data' 参数
            data = response.json().get('data', None)
            return data
        except ValueError:
            print("响应内容解析失败")
            return None
    else:
        print(f"请求失败，状态码：{response.status_code}")
        return None


def process_data(items, date):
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
    data = data[~((data[1].str.contains("ST", na=False)) | (data[7] == False))]
    # 初始化一个空的列表，用来存储新列的值
    new_column = []
    sectors = []
    # 使用 iterrows() 迭代 DataFrame 的每一行
    for index, row in data.iterrows():
        # 在每一行里进行处理，这里假设我们要从第 7 列的数据（时间戳）生成一个新的时间格式
        timestamp = row[6]  # 假设第7列是时间戳
        formatted_time = time.strftime("%H:%M:%S", time.localtime(timestamp))  # 格式化时间
        new_column.append(formatted_time)  # 添加到列表
        sector = row[8]
        arr = []
        if not sector:
            arr.append('')
        else:
            for sec in sector:
                name = ''
                if 'name' in sec:
                    name = sec['name']
                arr.append(name)
        sectors.append(','.join(arr))

    # 将新列添加到 DataFrame 中
    data['time'] = new_column
    data['sector'] = sectors
    data['stime'] = date
    # 使用 concat() 组合多个列，并给新列命名
    new_data = pd.concat([data['stime'], data['time'], data[0], data[1], data[4], data[11], data['sector']], axis=1)
    new_data.columns = ['日期', '涨停时间', '股票代码', '股票名', '流通市值', '上板信息(天/板)', '板块信息']
    # 重置索引，确保从0开始
    new_data.reset_index(drop=True, inplace=True)
    # 保存到CSV文件
    file_name = add_temp_to_filename(f'./data/涨停股票/{date}.csv')
    new_data.to_csv(file_name, index=False, header=True, encoding='utf-8-sig')


def main(start_date: str, end_date: str):
    """
            获取涨停数据并存到文件中
            start_date (str): 开始日期，格式为 '%Y-%m-%d'，例如 '2024-02-12'。
            end_date (str): 结束日期，格式为 '%Y-%m-%d'，例如 '2024-02-15'。
        """
    date_range = get_trading_days_in_range(start_date, end_date)
    for date in date_range:
        print(date)
        data = get_up_limit_constituent_stocks(date)
        if not data or 'items' not in data:
            print("'items' 不存在，跳过处理, " + date)
            continue
        process_data(data['items'], date)
        time.sleep(0.5)


if __name__ == "__main__":
    main('2024-03-20', '2025-02-19')

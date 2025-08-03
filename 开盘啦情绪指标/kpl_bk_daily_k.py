import requests
import pandas as pd
from utils.file_utils import get_csv_files
import os
from typing import List

"""
获取  存在个股涨停的板块  日K线数据
"""

def _get_plate_kline_day(
    stock_id: str = "801045",
    index: int = 0,
    st: str = "10000",
    device_id: str = "4c3b6a4c-301d-39fa-8e8a-ca2620693663",
    version: str = "5.20.0.2"
) -> dict:
    """
    获取某指数的历史日K线数据

    参数:
        stock_id (str): 板块或指数代码，如 '801045'
        index (int): 起始索引（分页用），默认 0 表示最新
        st (str): 暂未知含义（可能是 session token 或排序方式），默认 '850'
        device_id (str): 设备ID
        version (str): 版本号，默认 '5.20.0.2'

    返回:
        dict: 返回的JSON数据（或失败时返回包含错误信息的字典）
    """
    url = "https://apphis.longhuvip.com/w1/api/index.php"

    headers = {
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 12; V2362A Build/58aa313.0)",
        "Host": "apphis.longhuvip.com",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip"
    }

    data = {
        "st": st,
        "a": "GetPlateKLineDay",
        "c": "ZhiShuKLine",
        "PhoneOSNew": "1",
        # "DeviceID": device_id,
        "VerSion": version,
        "Token": "0",
        "Index": str(index),
        "apiv": "w41",
        "Type": "d",
        "StockID": stock_id,
        "UserID": "0"
    }

    response = requests.post(url, headers=headers, data=data)
    return response.json()

def get_plate_kline_day_df(stock_id, index):
    result = _get_plate_kline_day(stock_id=stock_id, index=index)

    dateTimeList = result['x']
    priceList = result['y']

    openList = [row[0] for row in priceList]
    closeList = [row[1] for row in priceList]
    highList = [row[2] for row in priceList]
    lowList = [row[3] for row in priceList]

    volList = result['vol']
    DDJEList = result['DDJE']
    amountList = result['bal']

    df = pd.DataFrame({
        'datetime': dateTimeList,
        'open': openList,
        'close': closeList,
        'high': highList,
        'low': lowList,
        'volume': volList,
        'NetLargeOrder': DDJEList,
        'turnover': amountList
    })
    return df


def get_all_bk_code_from_kpl_limit(data_path: str) -> List[str]:
    """
    从指定路径中的所有CSV文件中读取数据，提取“板块代码”列，并返回去重后的板块代码列表。

    Args:
        data_path (str): CSV文件所在的目录路径。

    Returns:
        List[str]: 去重后的板块代码列表。
    """
    bk_codes = set()  # 使用集合来存储板块代码，自动去重

    # 获取路径下所有的CSV文件
    csv_files = get_csv_files(data_path)

    for file in csv_files:
        file_path = os.path.join(data_path, file)
        # 读取CSV文件
        df = pd.read_csv(file_path)

        # 检查“板块代码”列是否存在
        if '板块代码' in df.columns:
            # 将“板块代码”列的数据添加到集合中
            bk_codes.update(df['板块代码'].dropna().apply(lambda x: str(int(x)) if isinstance(x, (float, int)) else str(x)).unique())

    # 将集合转换为列表并返回
    return list(bk_codes)


# 示例调用
if __name__ == "__main__":
    bk_codes = get_all_bk_code_from_kpl_limit(os.path.join('data', 'kpl涨停天梯数据'))
    for code in bk_codes:
        df = get_plate_kline_day_df(stock_id=code, index=0)
        df.to_csv(os.path.join('data', 'kpl连扳天梯出现的板块日K', f"{code}.csv"), index=False, encoding='utf-8-sig')
        print(f"数据已保存为 {code}")

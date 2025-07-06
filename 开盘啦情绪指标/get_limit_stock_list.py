import os.path

import requests
import pandas as pd
import time
import datetime
from loguru import logger
from utils.util import get_trading_days_in_range

def get_custom_stock_list(
    day: str = '2025-07-03',
    index: int = 0,
    st: int = 30,
    pid_type: int = 1,
    type_: int = 6,
    version: str = '5.18.0.9',
    phone_os_new: int = 2,
    order: int = 1
):
    url = 'https://apphis.longhuvip.com/w1/api/index.php'

    headers = {
        'Host': 'apphis.longhuvip.com',
        'Content-Type': 'application/x-www-form-urlencoded; charset=utf-8',
        'Connection': 'keep-alive',
        'Accept': '*/*',
        'User-Agent': 'lhb/5.18.9 (com.kaipanla.www; build:0; iOS 18.5.0) Alamofire/4.9.1',
        'Accept-Language': 'zh-Hans-CN;q=1.0',
        'Accept-Encoding': 'gzip;q=1.0, compress;q=0.5'
    }

    data = {
        'Day': day,
        'Filter': '0',
        'FilterGem': '0',
        'FilterMotherboard': '0',
        'FilterTIB': '0',
        'Index': str(index),
        'Is_st': '0',
        'Order': str(order),
        'PhoneOSNew': str(phone_os_new),
        'PidType': str(pid_type),
        'Type': str(type_),
        'VerSion': version,
        'a': 'HisDaBanList',
        'apiv': 'w39',
        'c': 'HisHomeDingPan',
        'st': str(st)
    }

    response = requests.post(url, headers=headers, data=data)
    try:
        return response.json()
    except ValueError:
        return {}

def get_all_pages(
    day: str = '2025-06-26',
    pid_type: int = 1,
    type_: int = 6,
    st: int = 30,
    max_index: int = 150,
    sleep_time: float = 0.5
):
    all_data = []
    for index in range(0, max_index, st):
        print(f"获取第 {index // st + 1} 页 (Index={index})...")
        result = get_custom_stock_list(day=day, index=index, st=st, pid_type=pid_type, type_=type_)
        if 'list' in result and result['list']:
            all_data.extend(result['list'])
        else:
            print("无更多数据，停止抓取。")
            break
        time.sleep(sleep_time)  # 避免过快请求被封
    df = pd.DataFrame(all_data)
    if not df.empty:
        # df.columns = [
        #     '股票代码', '股票名称', '字段1', '字段2', '涨跌幅', '字段3', '字段4', '字段5', '封单', '字段7',
        #     '连扳数', '题材概念', '净额', '成交额', '换手率', '总市值', '板块名', '字段10', '流通市值', '封板价',
        #     '字段11', '涨速', '振幅', '最大封单', '字段13', '字段14', '板块代码', '板块涨停数量', '字段17',
        #     '收盘价', '字段18', '字段19', '字段20'
        # ]
        columns_map = {
            '股票代码': 0,
            '股票名称': 1,
            '涨停时间': 6,
            '最后涨停时间': 25,
            '封单': 8,
            '最大封单': 23,
            '连扳数': 10,
            '是否炸板': 24,
            '净额': 12,
            '成交额': 13,
            '换手率': 14,
            '实际市值': 15,
            '板块名': 16,
            '板块代码': 26,
            '板块涨停数量': 27,
            '题材概念': 11
        }
        df = df[list(columns_map.values())]
        df.columns = list(columns_map.keys())
        df['涨停时间'] = df['涨停时间'].apply(
            lambda ts: datetime.datetime.fromtimestamp(ts).strftime("%H:%M:%S"))
        df['最后涨停时间'] = df['最后涨停时间'].apply(
            lambda ts: datetime.datetime.fromtimestamp(ts).strftime("%H:%M:%S"))
    else:
        logger.error(f"{day} 数据为空，请检查")
    return df

# 示例运行
if __name__ == '__main__':

    start_date = '2022-01-01'
    end_date = '2025-07-04'
    date_range = get_trading_days_in_range(start_date, end_date)

    date_list = [datetime.datetime.strptime(d, "%Y%m%d").strftime("%Y-%m-%d") for d in date_range]
    for day in date_list:
        df_all = get_all_pages(day=day, max_index=150)

        # 保存为 CSV 文件
        filename = f'stock_data_{day}.csv'
        df_all.to_csv(os.path.join('data', 'kpl涨停天梯数据', filename), index=False, encoding='utf-8-sig')
        print(f"数据已保存为 {filename}")

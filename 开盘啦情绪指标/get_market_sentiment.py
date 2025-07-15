"""
获取开盘啦市场情绪
"""
from loguru import logger
import pandas as pd
import requests, json
import os
from utils.util import get_trading_days_in_range
import datetime

def get_market_sentiment(date: str) -> pd.DataFrame:
    """
    获取开盘啦市场情绪指标
    :return:
    """
    try:
        url = "https://apphis.longhuvip.com/w1/api/index.php"
        data = {
            "Day": date,
            "PhoneOSNew": "2",
            "VerSion": "5.17.0.9",
            "a": "HisZhangFuDetail",
            "apiv": "w38",
            "c": "HisHomeDingPan",
        }
        headers = {
            "Host": "apphis.longhuvip.com",
            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
            "Connection": "keep-alive",
            "Accept": "*/*",
            "User-Agent": "lhb/5.17.9 (com.kaipanla.www; build:0; iOS 18.1.1) Alamofire/4.9.1",
            "Accept-Language": "zh-Hans-CN;q=1.0",
            "Accept-Encoding": "gzip;q=1.0, compress;q=0.5"
        }

        response = requests.post(url, headers=headers, data=data, verify=False)
        response.encoding = response.apparent_encoding
        data = json.loads(response.text)['info']  # 可能会抛出 JSONDecodeError
        # 将每个值转换为字符串
        data_str = {k: str(v) for k, v in data.items()}
        # 在数据前面加一个时间字段
        data_with_time = {'日期': date, **data_str}
        df = pd.DataFrame([data_with_time])
        cols = [
            "日期", "非ST跌停", "非ST涨停", "ST跌停", "ST涨停", "上涨家数",
            "下跌家数", "涨停", "跌停", "全市场量能", "昨日_全市场总量能", "上证量能", "上证_昨日总量能"
        ]
        df.rename(columns={
            "SJDT": "非ST跌停",
            "SJZT": "非ST涨停",
            "STDT": "ST跌停",
            "STZT": "ST涨停",
            "SZJS": "上涨家数",
            "XDJS": "下跌家数",
            "ZT": "涨停",
            'DT': "跌停",
            "qscln": "全市场量能",
            'q_zrtj': '昨日_全市场总量能',
            'szln': "上证量能",
            's_zrtj': '上证_昨日总量能',
        }, inplace=True)
        df = df[[c for c in cols if c in df.columns]]
        return df
    except Exception as e:
        logger.error(f"获取数据失败:{e}")
        return pd.DataFrame()

if __name__ == '__main__':
    start_date = '2021-01-01'
    end_date = '2025-07-10'
    date_range = get_trading_days_in_range(start_date, end_date)

    date_list = [datetime.datetime.strptime(d, "%Y%m%d").strftime("%Y-%m-%d") for d in date_range]
    for day in date_list:
        print(f"开始获取{day}的市场情绪数据")
        dir_path = os.path.dirname(os.path.abspath(__file__))
        sentiment_df = get_market_sentiment(day)
        file_name = os.path.join(dir_path, f'./data/市场情绪数据/sentiment.csv')
        file_exists = os.path.exists(file_name)
        sentiment_df.to_csv(
            file_name,
            mode='a',  # 'a' 表示追加，不会覆盖
            header=not file_exists,  # 如果文件不存在才写表头，存在则不写
            index=False,
            encoding='utf-8-sig'
        )

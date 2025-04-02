"""
获取开盘啦：涨停家数，连扳高度，综合强度（情绪温度），最大回撤个数（回撤超过10个点）
"""
from loguru import logger
import pandas as pd
import requests, json
from utils.util import add_temp_to_filename, get_trading_days_in_range

def get_limit_sentiment() -> pd.DataFrame:
    """
    获取开盘啦涨跌停情绪指标
    :return:
    """
    try:
        url = "https://apphis.longhuvip.com/w1/api/index.php"
        params = {
            "Index": 1,
            "PhoneOSNew": 2,
            # "VerSion": "5.17.0.9",
            "a": "ChangeStatistics",
            # "apiv": "w38",
            "c": "HisHomeDingPan",
            "st": 1000
        }
        headers = {
            "Host": "apphis.longhuvip.com",
            "Accept-Language": "zh-Hans-CN;q=1.0",
            "Accept": "*/*",
            "Connection": "keep-alive",
            "Accept-Encoding": "gzip;q=1.0, compress;q=0.5",
            "User-Agent": "lhb/5.17.9 (com.kaipanla.www; build:0; iOS 18.1.1) Alamofire/4.9.1"
        }

        response = requests.get(url, headers=headers, params=params)
        response.encoding = response.apparent_encoding
        data = json.loads(response.text)['info']  # 可能会抛出 JSONDecodeError
        df = pd.DataFrame(data)
        df.rename(columns={
            "ztjs": "涨停家数",
            "lbgd": "连扳高度",
            "strong": "综合强度",
            "df_num": "最大回撤个数",
            "Day": "日期"
        }, inplace=True)
        df = df[['日期'] + [col for col in df.columns if col != '日期']]
        return df
    except Exception as e:
        logger.error(f"获取数据失败:{e}")
        return pd.DataFrame()

if __name__ == '__main__':

    sentiment_df = get_limit_sentiment()
    file_name = add_temp_to_filename(f'./data/涨跌停情绪数据/sentiment.csv')
    sentiment_df.to_csv(file_name, index=False, header=True, encoding='utf-8-sig')

from typing import Optional, List
import pandas as pd
import pywencai
import pandas_market_calendars as mcal
from dateutil import parser

def get_trading_days_in_range(start_time: str, end_time: str) -> List:
    """
    获取上海证券交易所的交易日历（A股）
    :param start_time: str %Y%m%d
    :param end_time: str %Y%m%d
    :return:
    """
    shse = mcal.get_calendar('SSE')
    # 获取指定日期范围内的所有交易日
    schedule = shse.valid_days(start_date=pd.Timestamp(start_time), end_date=pd.Timestamp(end_time))
    # 将交易日转换为 'YYYYMMDD' 格式的字符串
    formatted_trading_days = schedule.strftime('%Y%m%d').tolist()
    # 返回格式化后的交易日列表
    return formatted_trading_days

def format_date(input_string: str, output_format: str) -> str:
    """
    自动将日期字符串转成想要的格式
    ex: "2023-12-31", "%Y/%m/%d"
    :param input_string:
    :param output_format:
    :return:
    """
    # 使用 dateutil 自动解析输入日期
    date_obj = parser.parse(input_string)
    # 转换为目标格式
    return date_obj.strftime(output_format)

def wencai_ans(query: str) -> Optional[pd.DataFrame]:
    res = pywencai.get(query=query)
    if (not isinstance(res, pd.DataFrame)) or res.empty:
        return res
    prefix = 'a股市值'
    matching_columns = [col for col in res.columns if col.startswith(prefix)]
    selected_columns = ['股票代码', '股票简称'] + matching_columns
    res = res[selected_columns]
    return res

if __name__ == '__main__':
    trade_date = get_trading_days_in_range("20240101", "20250301")
    # date_list = [
    #     "2024/1/22", "2024/1/29", "2024/1/30", "2024/1/31",
    #     "2024/2/1", "2024/2/2", "2024/2/5", "2024/2/6", "2024/2/7",
    #     "2024/2/28", "2024/4/15", "2024/4/16", "2024/6/3", "2024/6/6",
    #     "2024/10/9", "2024/11/1", "2024/11/18", "2024/12/17", "2024/12/23",
    #     "2025/1/3", "2025/1/6"
    # ]
    date_list = ["20250224"]
    date_list = [format_date(d, "%Y%m%d") for d in date_list]
    for date in date_list:
        tomorrow = trade_date[trade_date.index(date) + 1]
        query = f"{date}首版或2板,{tomorrow}振幅大于7%,{tomorrow}最高价大于{date}收盘价,{tomorrow}收盘价小于{date}的收盘价,{tomorrow}最低价大于{date}的开盘价,{tomorrow}成交量小于{date}的成交量"
        print(f"{date}  {wencai_ans(query)}")

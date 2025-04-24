import os, requests, json
import akshare as ak
import pandas as pd
import urllib3
import pandas_market_calendars as mcal
from dateutil import parser
import tushare as ts
import functools
import time
import adata

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def sendMarkdownMsgNoImage(title: str, msg: str, urls: list) -> None:
    """
    飞书标签类型格式提醒
    ex:
    sendMarkdownMsgNoImage("放量妖债", f"{stock['stock_name']} 当前<font color='red'>**成交量放量(↑)**</font>")
    sendMarkdownMsgNoImage("放量妖债", f"{stock['stock_name']} 当前<font color='green'>**成交量缩量(↓)**</font>")

    :param title:
    :param msg:
    :param urls:
    :return:
    """
    message = {
        "msg_type": "interactive",
        "card": {
            "config": {
                "wide_screen_mode": True
            },
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": title
                },
                "template": "blue"
            },
            "elements": [
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": msg
                    }
                }
            ]
        }
    }
    for url in urls:
        headers = {'Content-Type': 'application/json'}
        requests.post(url, headers=headers, data=json.dumps(message))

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


def get_trading_days_in_range(start_time: str, end_time: str) -> list:
    """
    获取上海证券交易所的交易日历（A股）
    :param start_time: str 时间格式任意
    :param end_time: str 时间格式任意
    :return: list[%Y%m%d]
    """
    # 获取上海证券交易所的交易日历（A股）
    shse = mcal.get_calendar('SSE')

    # 获取指定日期范围内的所有交易日
    schedule = shse.valid_days(start_date=pd.Timestamp(start_time), end_date=pd.Timestamp(end_time))

    formatted_trading_days = schedule.strftime('%Y%m%d').tolist()

    # 返回格式化后的交易日列表
    return formatted_trading_days

def get_tushare_pro():
    current_dir = os.path.dirname(os.path.abspath(__file__))  # 获取当前文件所在目录
    with open(os.path.join(current_dir, '..','config', 'config.json'), 'r') as json_file:
        config = json.load(json_file)  # 将 JSON 数据解析为 Python 字典
    ts.set_token(config['tushare_token'])
    pro = ts.pro_api()
    return pro
def tushare_get_open_trade_dates(start_date: str, end_date: str) -> pd.DataFrame:
    """
    获取指定时间区间内的交易日历，返回仅包含开市日期的 DataFrame
    :param start_date: 开始日期，格式为 %Y%m%d
    :param end_date: 结束日期，格式为 %Y%m%d
    :return: 包含开市日期的 DataFrame
    """
    pro = get_tushare_pro()
    calendar = pro.trade_cal(start_date=start_date, end_date=end_date, fields='cal_date, is_open')
    open_dates = calendar[calendar['is_open'] == 1].reset_index(drop=True)
    # 按日期正序排列，日期以字符串形式返回
    open_dates = open_dates.sort_values(by='cal_date', ascending=True)
    open_dates['cal_date'] = open_dates['cal_date'].astype(str)
    return open_dates

def get_all_A_stocks_code():
    """
    装饰器：获取 A 股股票代码(沪深a股)列表,并将参数传递给原函数,使原函数全量获取A股数据
    获取的 code 是没有任何前后缀的!!!
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 获取股票列表
            stock_df = ak.stock_zh_a_spot_em() # 获取所有沪深京所有的股票代码
            stock_df = stock_df[~stock_df["代码"].str.startswith("8")]
            stock_list = stock_df["代码"].tolist()
            # 如果没有股票列表，则返回提示
            if not stock_list:
                raise ValueError("获取全量a股数据失败")
            for stock_code in stock_list:
                print(f"正在处理股票 {stock_code} ...")
                # 调用原函数，获取数据
                while True:
                    try:
                        func(stock_code, *args, **kwargs)
                        break
                    except Exception as e:
                        print(f"处理股票 {stock_code} 时出错: {e}, 准备休眠10s ...")
                        time.sleep(10)
        return wrapper
    return decorator

def get_all_concept_code_east():
    """
    装饰器：获取 东方财富所有的概念代码
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 东方财富所有的概念代码
            concept_df = adata.stock.info.all_concept_code_east()
            concept_list = concept_df["index_code"].tolist()
            if not concept_list:
                raise ValueError("获取全量东方财富所有的概念代码失败")
            for concept_code in concept_list:
                print(f"正在处理东方财富概念 {concept_code} ...")
                # 调用原函数，获取数据
                while True:
                    try:
                        func(concept_code, *args, **kwargs)
                        break
                    except Exception as e:
                        print(f"处理东方财富概念 {concept_code} 时出错: {e}, 准备休眠10s ...")
                        time.sleep(10)
        return wrapper
    return decorator

def get_all_industry_code_east():
    """
    装饰器：获取 东方财富所有的行业代码
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 东方财富所有的概念代码
            industry_df = ak.stock_board_industry_name_em()
            industry_list = industry_df["行业代码"].tolist()
            if not industry_list:
                raise ValueError("获取全量东方财富所有的行业代码失败")
            for industry_code in industry_list:
                print(f"正在处理东方财富行业 {industry_code} ...")
                # 调用原函数，获取数据
                while True:
                    try:
                        func(industry_code, *args, **kwargs)
                        break
                    except Exception as e:
                        print(f"处理东方财富行业 {industry_code} 时出错: {e}, 准备休眠10s ...")
                        time.sleep(10)
        return wrapper
    return decorator

if __name__ == '__main__':
    tushare_get_open_trade_dates("20230101", "20230120")

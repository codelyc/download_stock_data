import os, requests, json

import pandas as pd
import urllib3
import pandas_market_calendars as mcal
from dateutil import parser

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

def add_temp_to_filename(filename) -> str:
    # 判断文件是否存在
    if os.path.exists(filename):
        # 如果文件存在，添加 'temp' 到文件名后面
        dot_position = filename.rfind('.')
        # 替换最后一个 '.' 为 '_temp.'
        new_filename = filename[:dot_position] + '_temp' + filename[dot_position:]
        return new_filename
    else:
        return filename


def get_trading_days_in_range(start_time: str, end_time: str) -> list:
    # 获取上海证券交易所的交易日历（A股）
    shse = mcal.get_calendar('SSE')

    # 获取指定日期范围内的所有交易日
    schedule = shse.valid_days(start_date=pd.Timestamp(start_time), end_date=pd.Timestamp(end_time))

    formatted_trading_days = schedule.strftime('%Y%m%d').tolist()

    # 返回格式化后的交易日列表
    return formatted_trading_days


if __name__ == '__main__':
    test_data = ['801511', '新型工业化', 1032, 0.323, 0, 488122809, 10459474, 47856215, -37396741, 2.264, 2386245089728,
                 0, 13474700, 2998482036480, -1678924254, 40.4965, 28.4976, 4543, 0.323]
    for i in range(len(test_data)):
        print(f'{i}, {test_data[i]}')

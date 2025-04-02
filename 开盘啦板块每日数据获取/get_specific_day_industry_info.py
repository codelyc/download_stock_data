"""
通过日期，板块名/板块代码，得到当天具体行业数据信息
"""
import os
import pandas as pd
from utils.util import format_date

pd.set_option('display.max_columns', None)  # 显示所有列

def get_specific_day_industry_info(current_day: str, industry: str, column_list: list=None) -> None:
    """
    :param current_day:    可以是任意时间格式，
    :param industry:       输入可以是板块名，也可以是板块代码
    :param column_list:    打印需要显示的列list，默认为全部打印
    :return:
    """
    current_day = format_date(current_day, "%Y%m%d")
    industry_path = os.path.join('.', 'data', '板块数据')
    df = pd.read_csv(os.path.join(industry_path, current_day + '.csv'))
    if column_list:
        df = df[column_list + ['股票代码', '板块名称']]
    if industry.isdigit():
        print(df[df['股票代码'] == industry])
    else:
        print(df[df['板块名称'] == industry])


if __name__ == "__main__":
    # get_specific_day_industry_info('2025/1/10', '光学光电子')
    get_specific_day_industry_info('2025/2/12', '消费电子', ['当前涨幅_0930', '成交额_0930'])

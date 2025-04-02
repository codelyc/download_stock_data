# encoding:gbk
import pandas as pd
from xtquant import xtdata

rules_map = {
    '60': 9.5,
    '00': 9.5,
    '30': 19.5,
    '68': 19.5,
    '8': 29.5,
    'ST': 4.5,
    '159821': 19.5,
    '159681': 19.5,
    '588090': 19.5,
    '588000': 19.5,
    '588380': 19.5,
    '1': 9.5,
    '5': 9.5,
    'default': 20
}


def init(C):
    # 定时器 定时触发指定函数
    main(C)


def main(C):
    start_time = "20220101"
    end_time = "20240101"
    path = r'C:/code/data/test.csv'
    get_chinext_is_limit_down(path, start_time, end_time, C)


def get_stock_data1(C, stock_code, start_time, end_time=''):
    # down_history_data(stock_code,"1d",start_time,"")
    xtdata.download_history_data(stock_code, 'stoppricedata', start_time, end_time)
    stock_info = C.get_market_data_ex([], [stock_code], period="stoppricedata", start_time=start_time,
                                      end_time=end_time, count=-1, dividend_type='follow', fill_data=False,
                                      subscribe=True)
    return stock_info


def get_chinext_is_limit_down(path, start_time, end_time, C):
    """
            path (str): 存储路径
            start_date (str): 开始日期，格式为 'YYYYMMDD'，例如 '20240212'。
            end_date (str): 结束日期，格式为 'YYYYMMDD'，例如 '20240215'。
    """
    stocks = get_all_chinext_stock_code(C)
    # 初始化一个空的 DataFrame
    all_stock = pd.DataFrame(columns=['stime', 'stock_code'])
    for stock_code in stocks:
        # filter st
        #if not deal_stock_func_filter_st(stock_code, C):
        #    continue
        stock_info = get_stock_data(C, stock_code, start_time, end_time)
        if not stock_info:
            continue
        stock = stock_info.get(stock_code)
        stock_info = is_limit_down(stock, stock_code)
        if stock_info is None:
            continue
        all_stock = pd.concat([all_stock, stock_info], ignore_index=True)
        print(f"finish {stock_code}")
    all_stock.to_csv(path, index=False, header=True, encoding='utf-8-sig')
    print("end")


def deal_stock_func_filter_st(stock, C):
    '''
    过滤st和*st
    '''
    stock_name = C.get_stock_name(stock)
    if "st" in stock_name.lower():
        return False
    return True


def get_all_chinext_stock_code(C):
    stocks = C.get_stock_list_in_sector('沪深A股')
    return stocks


def get_stock_data(C, stock_code, start_time, end_time=''):
    # down_history_data(stock_code,"1d",start_time,"")
    stock_info = C.get_market_data_ex(['stime', 'open', 'high', 'low', 'close', 'volume'], [stock_code], period="1d",
                                      start_time=start_time, end_time=end_time, count=-1, dividend_type='follow',
                                      fill_data=False, subscribe=True)
    return stock_info


def is_limit_down(stock, stock_code):
    stock['prev_close'] = stock['close'].shift(1)  # 前一天的收盘价
    stock['expected_price'] = (stock['prev_close'] - stock['prev_close'] * get_limit_down_radio(stock_code) / 100).round(3)  # 理论价格
    stock['is_limit_down'] = (stock['high'] == stock['close']) & (stock['close'] <= stock['expected_price']) & (
            stock['high'] == stock['low'])
    limit_down_rows = stock[stock['is_limit_down']]

    if not limit_down_rows.empty:
        limit_down_rows['stock_code'] = stock_code
        # 只保留 'time' 和 'stock_code' 这两列
        new_data = limit_down_rows[['stime', 'stock_code']]
        return new_data
    return None


def get_limit_down_radio(stock_code) -> float:
    for key in rules_map:
        if stock_code.startswith(key):
            return rules_map[key]
    return 9.5

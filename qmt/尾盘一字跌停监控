#encoding:gbk
import pandas as pd
import numpy as np
from datetime import datetime, date
import os, json
import requests
import time  # 导入 timedelta 用于时间计算
from collections import defaultdict

class a():
    def __init__(self):
        self.trade_volume = 10000
        self.volume = {}
        self.tick_20 = {}
        self.log_set = {}
        self.tick = {}
        self.bidVol = {}  # 多档委卖量
        self.time = {}
        self.bonds = []
        self.DownStopPrice = {}
        self.stock_name_dict = {}
        self.stock_list = []
        self.stock_bidPrice = {}
        self.open_time = '091700'
        self.scan_start_time = '145700'
        self.scan_end_time = '150000'
        self.initFlag = False
        self.is_open = False
        self.scan_flag = False
        # 添加一个字典，用于跟踪每只股票的最后提醒时间   Node
        self.last_alert_time = {}
        # 设置提醒间隔（秒）
        self.alert_interval = 30  # 可以根据需要调整此值 Node

A = a()

FEIURL = ["https://open.feishu.cn/open-apis/bot/v2/hook/7459d3ff-5ce5-4e8c-97f0-27d650fb72f2",
          "https://open.feishu.cn/open-apis/bot/v2/hook/7157e034-7906-4e93-a20b-6caac6d7e895"]

def sendFeiMes(message, urlList=FEIURL, debug=0):
    if debug == 1:
        return
    for u in urlList:
        payload_message = {
            "msg_type": "text",
            "content": {
                "text": message
            }
        }
        headers = {
            'Content-Type': 'application/json'
        }
        response = requests.request("POST", u, headers=headers, data=json.dumps(payload_message))
        while response.status_code != 200:
            response = requests.request("POST", u, headers=headers, data=json.dumps(payload_message))
            time.sleep(0.5)


def init(C):
    A.acc = '8881334777'  # node
    A.acc_type = 'STOCK'
    C.interval_time = 400 # 定时函数，程序执行间隔时间
    C.run_time('Timing_Cycle', f'{C.interval_time}nMilliSecond', '2022-09-13 13:20:00', "SH")

def check_is_trade(C):
    """
    判断今天是否开市
    :param C:
    :return:
    """
    today = datetime.now().strftime("%Y%m%d")
    # trade_day = C.get_trading_dates('600000.SH', '', today, 1, '1d')[0]
    trade_day = C.get_full_tick(['000300.SH'])['000300.SH']['timetag'][:8]
    if (trade_day == None) or (trade_day != today):
        return False
    else:
        return True

def get_down_limit_stock(C):
    stock_dict = C.get_full_tick(C.get_stock_list_in_sector('沪深A股'))
    A.stock_list = []
    A.stock_name_dict = {}
    for stock, value in stock_dict.items():
        stock_info = C.get_instrumentdetail(stock)
        if value['lastPrice'] == stock_info["DownStopPrice"] and value['high'] == value['lastPrice']:
            A.stock_list.append(stock)
            A.DownStopPrice[stock] = stock_info["DownStopPrice"]
            A.stock_name_dict[stock] = C.get_stock_name(stock)
    print(f"[一字跌停监控] {len(A.stock_name_dict)}")
    print(f"[一字跌停监控] 监控股票: {A.stock_name_dict}")
    sendFeiMes(f"[一字跌停监控] 监控股票: {A.stock_name_dict}")

def my_int(C):
    A.log_set = {}
    A.DownStopPrice = {}
    A.scan_flag = False

def checkData(C):
    current_time_str = datetime.now().strftime("%H%M%S")
    if current_time_str >= A.open_time:
        if A.initFlag == False:
            A.log_set = set()
            A.initFlag = True
            A.is_open = check_is_trade(C)
            my_int(C)
            if A.is_open == True:
                print('[一字跌停监控]今天开市，运行ing..')
            else:
                print('[一字跌停监控] 程序今天不运行')
    else:
        A.initFlag = False
    if A.is_open == False:
        return False
    return True

def find_earliest_data(arr):
    for i in arr:
        if i != 0:
            return i
    return 0

def on_quote(datas):
    if A.is_open == False:
        return
    if datas is None:
        return
    for stk in datas.keys():
        print(datas)
        print(stk)
        

def handlebar(C):
    pass

def update_array(arr, value):
    """
    序列迭代更新，当新数据插入到最后面时，前面的第一个数据被删除，依次迭代
    """
    arr[:-1] = arr[1:]
    arr[-1] = value
    return arr
def Timing_Cycle(C):
    if not checkData(C):
        return
    current_time_str = datetime.now().strftime("%H%M%S")
    if A.scan_flag == False and current_time_str >= A.scan_start_time:
        get_down_limit_stock(C)
        A.scan_flag = True
    if len(A.stock_list) != 0:
        datas = C.get_full_tick(A.stock_list)
        for stk in datas.keys():
            try:
                if datas[stk]['bidPrice'][0] > 3000 and datas[stk]['lastPrice'] >= 2:
                    now = datetime.now()
                    formatted_time = now.strftime("%Y-%m-%d %H:%M:%S")
                    # 竞价时 买1==卖2   封单则为卖2 与 卖1 比  askVol卖单
                    sendFeiMes(f"{A.stock_name_dict[stk]}\n竞价挂单:{round(datas[stk]['bidPrice'][0]/10000, 2)}w / 压单{round(datas[stk]['askVol'][1]/10000, 1)}w\n{formatted_time}")
            except Exception as e:
                sendFeiMes(f"code is error:{e}")
    if current_time_str >= A.scan_end_time:
        A.stock_list = []
    
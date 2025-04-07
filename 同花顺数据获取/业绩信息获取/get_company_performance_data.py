"""
获取公司业绩数据
"""
import random
import time
from typing import Optional, Tuple
from utils.util import format_date, sendMarkdownMsgNoImage
import pandas as pd
import requests
import json


class PerformanceDataFetcher:
    def __init__(self):
        self.report_time = self.get_report_time_list()
        self.performance_type_advantage_list = ['盈利大增', '盈利略增', '扭亏为盈']
        self.performance_type_poor_list = ['盈利大减', '盈利略减', '连续亏损']
        self.feishu_url_list = [] # todo 需要添加飞书url

    def get_report_time_list(self) -> Optional[str]:
        """
        获取默认的report_time，方便后续获取财报数据
        :return:
        """
        url = "https://data.10jqka.com.cn/dataapi/performance_forecast/v1/report/?type=forecast"
        headers = {
            "Host": "data.10jqka.com.cn",
            "Accept": "application/json, text/plain, */*",
            "Sec-Fetch-Site": "same-site",
            "Accept-Language": "zh-CN,zh-Hans;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Sec-Fetch-Mode": "cors",
            "Origin": "https://eq.10jqka.com.cn",
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_3_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 hxFont/normal getHXAPPAdaptOldSetting/0 Language/zh-Hans getHXAPPAccessibilityMode/0 hxnoimage/0 getHXAPPFontSetting/normal VASdkVersion/1.2.1 VoiceAssistantVer/0 hxtheme/0 IHexin/11.60.80 (Royal Flush) userid/580943031 innerversion/I037.08.534 build/11.60.81 surveyVer/0 isVip/0",
            "Referer": "https://eq.10jqka.com.cn/",
            "Connection": "keep-alive",
            "Sec-Fetch-Dest": "empty"
        }

        response = requests.get(url, headers=headers)
        data = response.json().get('data')
        if not data:
            return None
        report = next((d['report'] for d in data if d['is_default']), None)
        return report


    def get_ths_company_performance(self, performance_type_list: list, exact_date: Optional[str]) -> pd.DataFrame:
        """
        爬取同花顺财务报表数据
        :param performance_type_list:
        :param exact_date: 必须是时间格式，或者None
        :return:
        """
        if not self.report_time:
            raise ValueError("获取默认业绩报告report有误, 请检查程序")
        url = "https://data.10jqka.com.cn/dataapi/performance_forecast/v2/notice_query"
        headers = {
            "Host": "data.10jqka.com.cn",
            "Accept": "application/json, text/plain, */*",
            "Sec-Fetch-Site": "same-site",
            "Accept-Language": "zh-CN,zh-Hans;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Sec-Fetch-Mode": "cors",
            "Content-Type": "application/json;charset=utf-8",
            "Origin": "https://eq.10jqka.com.cn",
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 hxFont/normal getHXAPPAdaptOldSetting/0 Language/zh-Hans getHXAPPAccessibilityMode/0 hxnoimage/0 getHXAPPFontSetting/normal VASdkVersion/1.2.1 VoiceAssistantVer/0 hxtheme/0 IHexin/11.60.80 (Royal Flush) userid/580943031 innerversion/I037.08.534 build/11.60.81 surveyVer/0 isVip/0",
            "Referer": "https://eq.10jqka.com.cn/",
            "Connection": "keep-alive",
            "Sec-Fetch-Dest": "empty"
        }

        all_data = []
        for type in performance_type_list:
            page = 1
            while page:
                data = {
                    "page": page,
                    "size": 100,
                    "filters": [
                        {"field": "report", "args": [f"{self.report_time}"], "exp": "equals"},
                        {"field": "performance_type", "args": [type], "exp": "equals"}
                    ],
                    "sort_field": "declare_date",
                    "sort_type": "desc"
                }
                response = requests.post(url, headers=headers, data=json.dumps(data)).json().get('data')
                if not isinstance(response, dict) or not response.get('data'):
                    break
                performance_data = response['data']
                if len(performance_data) < 100:
                    page = 0
                else:
                    page += 1
                performance_data = pd.DataFrame(performance_data)
                performance_data = performance_data[['stock_name', 'stock_code', 'second_industry', 'second_industry_code', 'end_date', 'declare_date', 'performance_type']]
                if exact_date:
                    exact_date = format_date(exact_date, "%Y-%m-%d")
                    performance_data = performance_data[performance_data['declare_date'] == exact_date]
                performance_data = performance_data.sort_values(by='second_industry_code')
                performance_data = performance_data.reset_index(drop=True)
                if not performance_data.empty:
                    all_data.append(performance_data)
                time.sleep(random.randint(3, 5)) # Todo 调试的时候可以关闭
        all_data = pd.concat(all_data, ignore_index=True)
        return all_data

    @classmethod
    def format_performance_data_to_str(cls, data_list: list) -> str:
        """
        格式化财报list数据
        :param data_list:
        :return:
        """
        format_str = ""
        for d in data_list:
            format_str += ": ".join(map(str, d)) + '\n'
        return format_str

    def get_company_performance_data(self, exact_date: Optional[str]=None) -> Tuple[list, list]:
        """
        获取指定日期的财报信息，并打印
        :param exact_date: 指定日期
        :return:
        """
        advantage_data = self.get_ths_company_performance(self.performance_type_advantage_list, "2025-02-28")
        advantage_count_list = advantage_data.groupby('second_industry_code').agg(count=('second_industry_code', 'count'),industry=('second_industry', 'first'))[['industry', 'count']].values.tolist()
        poor_data = self.get_ths_company_performance(self.performance_type_poor_list, exact_date)
        poor_count_list = poor_data.groupby('second_industry_code').agg(count=('second_industry_code', 'count'),industry=('second_industry', 'first'))[['industry', 'count']].values.tolist()
        return advantage_count_list, poor_count_list

    def send_feishu_company_performance(self, exact_date: Optional[str]=None) -> None:
        """
        飞书发送财报信息
        :param exact_date:
        :return:
        """
        advantage_count_list, poor_count_list = self.get_company_performance_data(exact_date)
        advantage_count_str = self.format_performance_data_to_str(advantage_count_list)
        poor_count_str = self.format_performance_data_to_str(poor_count_list)
        sendMarkdownMsgNoImage("财报监控", "<font color='red'>**营收(↑)**</font>\n" + advantage_count_str, self.feishu_url_list)
        sendMarkdownMsgNoImage("财报监控", "<font color='green'>**营收(↓)**</font>\n" + poor_count_str, self.feishu_url_list)

if __name__ == '__main__':
    fetcher = PerformanceDataFetcher()
    try:
        fetcher.send_feishu_company_performance()
    except Exception as e:
        print(f"程序报错: {e}")
    fetcher.send_feishu_company_performance()


from datetime import datetime

from 开盘啦板块每日数据获取.行业板块成分股数据 import get_field_data

if __name__ == '__main__':
    # 获取近两年的数据
    # "881163"
    # today = datetime.today()
    today = '20250228'
    # today = datetime.strptime('20240410', '%Y%m%d')
    two_years_ago = '20240726'
    date_directory = f'./data/精选个股数据'
    field_directory = f'./data/精选板块/20230818.csv'
    get_field_data(two_years_ago, today, date_directory, field_directory)

from datetime import datetime

from 开盘啦板块每日数据获取.行业成分股数据 import get_industry_components_data

if __name__ == '__main__':
    # 获取近两年的数据
    # "881163"
    start_date = '20240726'
    end_date = '20250228'
    output_dir = f'./data/精选板块成分个股数据'
    snapshot_file = f'./data/精选板块当天数据快照/20230818.csv'
    get_industry_components_data(start_date, end_date, output_dir, snapshot_file)

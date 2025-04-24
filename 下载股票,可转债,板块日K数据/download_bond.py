import os, json
import time
import pandas as pd
import tushare as ts
from utils.file_utils import save_dataframe_to_csv
from utils.util import get_tushare_pro

def get_convertible_stock_mapping() -> pd.DataFrame:
    """
    获取可转债与股票的映射关系，返回包含 'bond_code' 和 'stock_code' 两列的 DataFrame
    """
    pro = get_tushare_pro()
    df = pro.cb_basic(fields="ts_code, bond_short_name, stk_code, issue_size, list_date, delist_date, newest_rating")
    df.columns = ['bond_code', 'bond_name', 'stock_code', 'issue_size', 'list_date', 'delist_date', 'rating']
    df = df[['bond_code', 'stock_code']]
    df = df[df['stock_code'].notnull()].reset_index(drop=True)
    return df

def download_convertible_bond_remaining_amount(start_date: str, output_dir: str) -> None:
    """
    下载可转债剩余金额。

    接口文档：https://tushare.pro/document/2?doc_id=247

    参数:
        :param start_date: 数据过滤起始日期，格式为 %Y%m%d。将保留“债摘牌日”大于等于该日期的记录。
        :param output_dir: 数据保存的目录，要求该目录为 Mydata 下的子目录（例如传入 'lude' 表示保存到 Mydata/lude）。
    返回:
        None

    说明:
        对于每个可转债记录，如果下载过程中发生错误，则会无限重试，直到成功下载数据。
    """
    pro = get_tushare_pro()

    # 获取可转债基本信息
    convertible_df = pro.cb_basic(fields="ts_code, bond_short_name, stk_code, issue_size, list_date, delist_date, newest_rating")
    convertible_df.columns = ['转债代码', '转债简称', '股票代码', '债发行总额（元）', '债上市日期', '债摘牌日', '债最新信用等级']

    # 填充“债摘牌日”空值，并过滤出债摘牌日大于等于 start_date 的记录
    convertible_df['债摘牌日'] = convertible_df['债摘牌日'].fillna('9999-01-01')
    convertible_df = convertible_df[convertible_df['债摘牌日'] >= start_date].reset_index(drop=True)

    # 遍历每个可转债记录，下载每日指标数据
    for _, row in convertible_df.iterrows():
        bond_code = row['转债代码']
        while True:
            try:
                bond_data = pro.cb_share(ts_code=bond_code, fields="ts_code, bond_short_name, end_date, remain_size")
                bond_data.columns = ['债券代码', '债券简称', '统计截止日期', '可转债剩余金额']
                output_file = os.path.join(output_dir, f"{bond_code.split('.')[0]}.csv")
                if not bond_data.empty:
                    bond_data.to_csv(output_file, index=False, encoding='utf-8')
                    print(f"Finished downloading data for {bond_code}")
                else:
                    print(f"No data for {bond_code}")
                break  # 成功下载后跳出无限重试循环
            except Exception as e:
                print(f"Error for {bond_code}: {e}. Retrying...")
                time.sleep(15)




if __name__ == '__main__':

    current_dir = os.path.dirname(os.path.abspath(__file__))  # 获取当前文件所在目录

    # 下载可转债每日指标数据
    download_convertible_bond_remaining_amount(start_date="2020101", output_dir=os.path.join(current_dir, 'data', "可转债每日指标"))

    # 获取可转债与股票的映射关
    bond_mapping = get_convertible_stock_mapping()

    
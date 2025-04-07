"""
通过股票代码名，获取对应开盘啦的板块名
"""
import os
import pandas as pd

def format_stockDf_code(stockDf: pd.DataFrame, column: str="股票代码") -> pd.DataFrame:
    """
    格式化stockDf数据的股票代码，使其为str类型，且左填充6位
    :param stockDf:
    :param column:
    :return:
    """
    stockDf[column] = stockDf[column].astype(str).str.zfill(6)
    return stockDf


def get_stock_industry_info(stock: str, currentData: str="20250211") -> str:
    """
    通过股票名得到股票所在的板块
    :param stock:
    :param currentData:
    :return:
    """
    industry_composition_path = os.path.join(".", "data", "行业成分个股数据", currentData)
    industry_path = os.path.join(".", "data", "板块数据", currentData + ".csv")
    industry_df = pd.read_csv(industry_path )
    csv_files = [f for f in os.listdir(industry_composition_path) if f.endswith('.csv')]
    for csv_file in csv_files:
        stock_df = pd.read_csv(os.path.join(industry_composition_path, csv_file))
        stock_df = format_stockDf_code(stock_df)
        if stock in stock_df['股票代码'].values:
            industry_df = format_stockDf_code(industry_df)
            industry_name = industry_df[industry_df['股票代码'] == csv_file.split(".")[0]]['板块名称'].values[0]
            print(f"{stock}  板块名:{industry_name}")
            return industry_name
    print(f"{stock} 没找到板块名")
    return ""


if __name__ == "__main__":
    get_stock_industry_info("688553")

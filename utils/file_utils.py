import os
import pandas as pd
from typing import Optional, List

def add_temp_to_filename(filename: str) -> str:
    # 判断文件是否存在
    if os.path.exists(filename):
        # 如果文件存在，添加 'temp' 到文件名后面
        dot_position = filename.rfind('.')
        # 替换最后一个 '.' 为 '_temp.'
        new_filename = filename[:dot_position] + '_temp' + filename[dot_position:]
        return new_filename
    else:
        return filename


def save_dataframe_to_csv(data: pd.DataFrame, path: str, columns: Optional[List] = None) -> None:
    """
    将数据存储为csv文件
    :param data:
    :param path:
    :param columns:
    :return:
    """
    directory = os.path.dirname(path)
    if directory and not os.path.exists(directory):
        os.makedirs(directory)

    # 如果文件存在，则删除文件
    if os.path.exists(path):
        os.remove(path)

    # 将时间和股票代码的列表转换为 DataFrame
    result_df = pd.DataFrame(data, columns=columns)
    if columns is not None:
        result_df = pd.DataFrame(data, columns=columns)
    else:
        result_df = data
    # 保存到CSV文件
    result_df.to_csv(path, index=False, header=True, encoding='utf-8-sig')


def print_dataframe(df: pd.DataFrame, head: int = None) -> None:
    """
    打印 DataFrame，若指定 head 则打印前几行
    """
    pd.set_option('display.max_rows', None)
    pd.set_option('display.max_columns', None)
    if head is not None:
        print(df.head(head))
    else:
        print(df)
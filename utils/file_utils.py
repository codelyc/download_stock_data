import os
import pandas as pd
from typing import Optional, List, Callable
import functools
import inspect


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

def save_to_stock_code_csv(dir_path: str):
    """
    装饰器：保存函数返回的 DataFrame 到 dir_path/{stock_code}.csv
    被装饰的函数必须要有stock_code参数
    :param dir_path: 保存的目录
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 获取函数参数名和值的绑定关系
            bound_args = inspect.signature(func).bind(*args, **kwargs)
            bound_args.apply_defaults()

            # 获取 stock_code 参数的值
            stock_code = bound_args.arguments.get("stock_code")
            if stock_code is None:
                raise ValueError("函数中必须包含名为 'stock_code' 的参数")

            # 构造完整保存路径
            os.makedirs(dir_path, exist_ok=True)
            file_path = os.path.join(dir_path, f"{stock_code}.csv")

            # 调用函数
            df = func(*args, **kwargs)

            if not isinstance(df, pd.DataFrame):
                raise ValueError("被装饰函数必须返回 pandas.DataFrame")

            # 保存为 CSV
            if os.path.exists(file_path):
                os.remove(file_path)

            df.to_csv(file_path, index=False, header=True, encoding='utf-8-sig')
            return df
        return wrapper
    return decorator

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


def get_csv_files(directory: str) -> List[str]:
    """
    获取指定目录下所有的CSV文件。

    Args:
        directory (str): 要扫描的目录路径。

    Returns:
        List[str]: 目录中所有CSV文件的文件名列表。
    """
    # 获取当前目录下所有文件
    files = os.listdir(directory)

    # 过滤出以'.csv'结尾的文件
    csv_files = [file for file in files if file.endswith('.csv')]

    return csv_files
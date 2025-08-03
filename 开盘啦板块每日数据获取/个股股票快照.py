import requests
import pandas as pd
import json
from datetime import datetime
import os
import time

def get_single_page_data(date, index):
    """
    获取单页股票排行信息
    
    Args:
        date (str): 日期，格式为 'YYYY-MM-DD'
        index (int): 索引
    
    Returns:
        pd.DataFrame: 单页股票排行数据
    """
    url = 'https://apphwhq.longhuvip.com/w1/api/index.php'
    
    headers = {
        'Host': 'apphwhq.longhuvip.com',
        'Content-Type': 'application/x-www-form-urlencoded; charset=utf-8',
        'Connection': 'keep-alive',
        'Accept': '*/*',
        'User-Agent': 'lhb/5.20.9 (com.kaipanla.www; build:1; iOS 18.5.0) Alamofire/4.9.1',
        'Accept-Language': 'zh-Hans-CN;q=1.0',
        'Accept-Encoding': 'gzip;q=1.0, compress;q=0.5'
    }
    
    data = {
        'Date': date,
        'Filter': '0',
        'FilterBJS': '1',
        'FilterGem': '0',
        'FilterMotherboard': '0',
        'FilterTIB': '0',
        'Isst': '0',
        'Order': '1',
        'PhoneOSNew': '2',
        'Ratio': '6',
        'Type': '6',
        'VerSion': '5.20.0.9',
        'a': 'RealRankingInfo_W8',
        'apiv': 'w41',
        'c': 'NewStockRanking',
        'index': str(index),
        'st': '50'
    }
    
    try:
        response = requests.post(url, headers=headers, data=data)
        response.raise_for_status()
        result = response.json()
        
        # 检查返回数据是否有效
        if 'list' in result:
            df = pd.DataFrame(result['list'])
            print(f"获取到第 {index} 页数据，共 {len(df)} 条记录")
            return df
        else:
            print(f"第 {index} 页数据为空，停止获取")
            return pd.DataFrame()
            
    except requests.exceptions.RequestException as e:
        print(f"请求第 {index} 页失败: {e}")
        return pd.DataFrame()
    except json.JSONDecodeError as e:
        print(f"第 {index} 页JSON解析失败: {e}")
        return pd.DataFrame()
    except Exception as e:
        print(f"第 {index} 页其他错误: {e}")
        return pd.DataFrame()

def get_all_stock_ranking_info(date, max_pages=2000, delay=0.5):
    """
    获取所有股票排行信息（循环获取直到数据为空）
    
    Args:
        date (str): 日期，格式为 'YYYY-MM-DD'
        max_pages (int): 最大页数限制，防止无限循环
        delay (float): 请求间隔时间（秒），避免请求过于频繁
    
    Returns:
        pd.DataFrame: 合并后的所有股票排行数据
    """
    all_dataframes = []
    index = 0
    
    print(f"开始获取 {date} 的股票排行数据...")
    
    while index < max_pages:
        # 获取单页数据
        df = get_single_page_data(date, index)
        
        # 如果数据为空，停止循环
        if df.empty:
            print(f"在第 {index} 页遇到空数据，停止获取")
            break
        
        # 将有效数据添加到列表
        all_dataframes.append(df)
        index += 1
        
        # 添加延迟，避免请求过于频繁
        if delay > 0:
            time.sleep(delay)
    
    # 合并所有数据
    if all_dataframes:
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        print(f"\n总共获取了 {len(all_dataframes)} 页数据，合并后共 {len(combined_df)} 条记录")
        
        # 创建保存目录
        save_dir = 'data/个股股票快照'
        os.makedirs(save_dir, exist_ok=True)
        
        # 生成文件名
        filename = f"股票排行_全部_{date.replace('-', '')}.csv"
        filepath = os.path.join(save_dir, filename)
        
        # 保存为CSV文件
        combined_df.to_csv(filepath, index=False, encoding='utf-8-sig')
        print(f"合并数据已保存到: {filepath}")
        
        return combined_df
    else:
        print("未获取到任何有效数据")
        return pd.DataFrame()

# 使用示例
if __name__ == "__main__":
    # 示例：获取2025-07-31的所有数据
    date = '2025-08-01'
    
    df = get_all_stock_ranking_info(date)
    
    if not df.empty:
        print(f"\n最终获取到 {len(df)} 条数据")
        print("\n数据预览:")
        print(df.head(10))
        print("\n数据列名:")
        print(df.columns.tolist())
        print("\n数据统计信息:")
        print(df.info())
    else:
        print("未获取到数据")
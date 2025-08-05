import pandas as pd
import os

def update_news_confirmation(csv_file_path):
    """
    更新新闻数据中的利好确认列
    将不为'利好'的值都设置为'中性'
    """
    try:
        print(f"正在读取文件: {csv_file_path}")
        
        # 读取CSV文件
        df = pd.read_csv(csv_file_path, encoding='utf-8')
        
        print(f"原始数据行数: {len(df)}")
        
        # 检查是否存在'利好确认'列
        if '利好确认' not in df.columns:
            print("错误：未找到'利好确认'列")
            print(f"可用列名: {list(df.columns)}")
            return False
        
        # 显示原始'利好确认'列的值分布
        print("\n原始'利好确认'列值分布:")
        print(df['利好确认'].value_counts(dropna=False))
        
        
        # 统计需要修改的行数
        rows_to_update = df['利好确认'] != '利好'
        update_count = rows_to_update.sum()
        
        print(f"\n需要更新的行数: {update_count}")
        
        # 将不为'利好'的值都设置为'中性'
        df.loc[rows_to_update, '利好确认'] = '中性'
        
        # 显示更新后的值分布
        print("\n更新后'利好确认'列值分布:")
        print(df['利好确认'].value_counts(dropna=False))
        
        # 保存更新后的文件
        output_file = csv_file_path.replace('.csv', '_updated.csv')
        df.to_csv(output_file, index=False, encoding='utf-8')
        
        print(f"\n更新完成！")
        print(f"更新后的文件保存为: {output_file}")
        print(f"共更新了 {update_count} 行数据")
        
        return True
        
    except FileNotFoundError:
        print(f"错误：文件不存在 - {csv_file_path}")
        return False
    except Exception as e:
        print(f"处理过程中发生错误: {str(e)}")
        return False

def main():
    # CSV文件路径
    csv_file = r"D:\code\download_stock_data\同花顺新闻\同花顺红字新闻训练_新闻明细.csv"
    
    # 检查文件是否存在
    if not os.path.exists(csv_file):
        print(f"错误：文件不存在 - {csv_file}")
        print("请确保CSV文件在当前目录下")
        return
    
    # 执行更新
    success = update_news_confirmation(csv_file)
    
    if success:
        print("\n=== 处理完成 ===")
        print("1. 原始文件已备份")
        print("2. 更新后的数据已保存到新文件")
        print("3. '利好确认'列现在只包含'利好'和'中性'两个值")
    else:
        print("\n处理失败，请检查错误信息")

if __name__ == "__main__":
    main()
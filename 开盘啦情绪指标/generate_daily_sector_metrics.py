import pandas as pd
import os
from tqdm import tqdm
import sys

# 将上级目录添加到sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def generate_metrics():
    """
    遍历每日股票数据，按板块生成包含相关指标的新文件。
    """
    # 定义目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    base_dir = os.path.join(current_dir, 'data')
    stock_data_dir = os.path.join(base_dir, 'kpl涨停天梯数据')
    output_dir = os.path.join(base_dir, 'kpl连扳天梯出现-合并涨停信息-板块日K')
    os.makedirs(output_dir, exist_ok=True)

    all_stock_files = [f for f in os.listdir(stock_data_dir) if f.startswith('stock_data_') and f.endswith('.csv')]
    all_metrics_by_sector = {}

    print("Processing daily stock data...")
    for stock_file in tqdm(all_stock_files, desc="Processing files"):
        file_path = os.path.join(stock_data_dir, stock_file)
        try:
            date_str = stock_file.replace('stock_data_', '').replace('.csv', '')
            datetime_int = int(date_str.replace('-', ''))
            
            daily_df = pd.read_csv(file_path)

            required_cols = ['板块代码', '连扳数', '最大封单', '板块涨停数量']
            if not all(col in daily_df.columns for col in required_cols):
                print(f"Warning: Skipping {stock_file} due to missing required columns.")
                continue

            daily_df['板块代码'] = pd.to_numeric(daily_df['板块代码'], errors='coerce').dropna().astype(int)

            grouped = daily_df.groupby('板块代码')

            for sector_code, group in grouped:
                if sector_code not in all_metrics_by_sector:
                    all_metrics_by_sector[sector_code] = []
                
                limit_up_count = group['板块涨停数量'].iloc[0] if not group.empty else 0
                max_consecutive_boards = group['连扳数'].max()
                max_sealed_volume = group['最大封单'].max()

                all_metrics_by_sector[sector_code].append({
                    'datetime': datetime_int,
                    '板块涨停数量': limit_up_count,
                    '最大连扳数': max_consecutive_boards,
                    '板块最大封单': max_sealed_volume
                })
        except Exception as e:
            print(f"Warning: Could not process file {stock_file}. Error: {e}")

    if not all_metrics_by_sector:
        print("No data was processed. Exiting.")
        return

    print(f"\nSaving processed data for {len(all_metrics_by_sector)} sectors...")
    for sector_code, metrics in tqdm(all_metrics_by_sector.items(), desc="Saving sector files"):
        output_file_path = os.path.join(output_dir, f"{sector_code}.csv")
        sector_df = pd.DataFrame(metrics)
        sector_df.sort_values(by='datetime', inplace=True)
        sector_df.to_csv(output_file_path, index=False, encoding='utf-8-sig')

    print(f"\nProcessing complete. All files saved in: {output_dir}")

    # 打印一个文件的示例
    example_file_path = os.path.join(output_dir, '801007.csv')
    if os.path.exists(example_file_path):
        print("\n--- Example output for 801007.csv ---")
        example_df = pd.read_csv(example_file_path)
        print("Head of the file:")
        print(example_df.head().to_string())
        print("\nTail of the file:")
        print(example_df.tail().to_string())

if __name__ == '__main__':
    generate_metrics() 
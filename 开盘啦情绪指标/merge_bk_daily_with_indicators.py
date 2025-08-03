import pandas as pd
import os
from tqdm import tqdm
import sys

"""
合并bk 日k 与 每日涨停指标 成一个新的数据
"""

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
                # Ensure sector_code is an integer before using it
                try:
                    sector_code_int = int(float(str(sector_code)))
                except (ValueError, TypeError):
                    print(f"Warning: Could not convert sector code '{sector_code}' to int. Skipping.")
                    continue

                if sector_code_int not in all_metrics_by_sector:
                    all_metrics_by_sector[sector_code_int] = []
                
                limit_up_count = group['板块涨停数量'].iloc[0] if not group.empty else 0
                max_consecutive_boards = group['连扳数'].max()
                max_sealed_volume = group['最大封单'].max()

                all_metrics_by_sector[sector_code_int].append({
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

    kline_dir = os.path.join(base_dir, 'kpl连扳天梯出现的板块日K')

    print(f"\nSaving processed data for {len(all_metrics_by_sector)} sectors...")
    for sector_code, metrics in tqdm(all_metrics_by_sector.items(), desc="Saving sector files"):
        # The sector_code from the dictionary keys is already an integer
        output_file_path = os.path.join(output_dir, f"{sector_code}.csv")
        
        # Create metrics dataframe
        sector_df = pd.DataFrame(metrics)
        if sector_df.empty:
            continue
        sector_df.sort_values(by='datetime', inplace=True)

        kline_file_path = os.path.join(kline_dir, f"{sector_code}.csv")
        if os.path.exists(kline_file_path):
            try:
                kline_df = pd.read_csv(kline_file_path)
                
                # Ensure datetime columns are of the same integer type for merging
                kline_df['datetime'] = pd.to_numeric(kline_df['datetime'].astype(str).str.replace('-', ''), errors='coerce')
                kline_df.dropna(subset=['datetime'], inplace=True)
                kline_df['datetime'] = kline_df['datetime'].astype(int)
                
                # Merge K-line data with metrics data
                merged_df = pd.merge(kline_df, sector_df, on='datetime', how='left')
                
                # Fill NaN values in metrics columns with 0 after merging
                metric_cols = ['板块涨停数量', '最大连扳数', '板块最大封单']
                for col in metric_cols:
                    if col in merged_df.columns:
                        merged_df[col] = merged_df[col].fillna(0)
                        # Try to convert to int, but allow float if necessary
                        try:
                            merged_df[col] = merged_df[col].astype(int)
                        except (ValueError, TypeError):
                            pass  # Keep as float if conversion fails
                
                merged_df.to_csv(output_file_path, index=False, encoding='utf-8-sig')

            except Exception as e:
                print(f"Could not merge for sector {sector_code}. Saving metrics only. Error: {e}")
                sector_df.to_csv(output_file_path, index=False, encoding='utf-8-sig')
        else:
            # If no K-line file, just save the metrics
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
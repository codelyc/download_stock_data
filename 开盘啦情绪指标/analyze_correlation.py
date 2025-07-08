import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
import seaborn as sns

# 设置 matplotlib 显示中文
matplotlib.rcParams['font.family'] = 'SimHei'
matplotlib.rcParams['axes.unicode_minus'] = False

def analyze_correlations(df, target_column, feature_columns):
    valid_df = df[feature_columns + [target_column]].dropna()
    corr_series = valid_df.corr()[target_column][feature_columns].sort_values(ascending=False)
    return corr_series

def generate_lianban_features(df):
    df = df.copy()
    df['next_close'] = df['close'].shift(-1)
    df['原始最大连扳数'] = df['最大连扳数']
    df['log_最大连扳数'] = np.log1p(df['最大连扳数'])
    winsor = df['最大连扳数'].quantile(0.99)
    df['winsor最大连扳数'] = df['最大连扳数'].clip(upper=winsor)
    df['rolling_mean_7'] = df['最大连扳数'].rolling(window=7, min_periods=1).mean()
    df['rolling_std_7'] = df['最大连扳数'].rolling(window=7, min_periods=1).std()
    median_val = df['最大连扳数'].median()
    df['中位偏离'] = df['最大连扳数'] - median_val
    df['最大连扳数_winsor_99'] = df['最大连扳数'].clip(upper=winsor)
    df['最大连扳数_clip10'] = df['最大连扳数'].clip(upper=10)

    def revise_lianban(row):
        if row['板块涨停数量'] == 1:
            return 0
        elif row['板块涨停数量'] > 1 and (row['最大连扳数'] - row['最大连扳数'] * 0.5) / (row['最大连扳数'] * 0.5) > 1:
            avg = row['最大连扳数'] * 0.5
            std = abs(row['最大连扳数'] - avg) * 0.3
            return avg + std
        else:
            return row['最大连扳数']
    df['修正后最大连扳数'] = df.apply(revise_lianban, axis=1)
    return df

def analyze_all_files(root_dir, feature_list, uncorrelated_threshold=0.1):
    all_results = []
    uncorrelated_df_list = []

    for file in os.listdir(root_dir):
        if file.endswith(".csv") and file[0].isdigit():
            file_path = os.path.join(root_dir, file)
            try:
                df = pd.read_csv(file_path)
                if 'datetime' not in df.columns:
                    continue

                df['datetime'] = pd.to_datetime(df['datetime'], format='%Y%m%d', errors='coerce')
                df['year'] = df['datetime'].dt.year
                df.set_index('datetime', inplace=True)

                if '最大连扳数' not in df.columns or 'close' not in df.columns:
                    continue

                df = generate_lianban_features(df)
                df_nonzero = df[df['最大连扳数'] != 0].copy()

                if len(df_nonzero) < 10:
                    continue

                corrs = analyze_correlations(df_nonzero, target_column='next_close', feature_columns=feature_list)
                corrs.name = file.replace(".csv", "")
                all_results.append(corrs)

                if all(corrs < uncorrelated_threshold):
                    uncorrelated_df_list.append(corrs)

            except Exception as e:
                print(f"[错误] 文件 {file} 处理失败：{e}")

    if not all_results:
        return None, None

    result_df = pd.DataFrame(all_results)
    result_df.index.name = "板块文件名"

    uncorrelated_df = pd.DataFrame(uncorrelated_df_list)
    if not uncorrelated_df.empty:
        uncorrelated_df.index.name = "板块文件名"

    return result_df, uncorrelated_df

def plot_bar(series, title, ylabel, filename, root_dir):
    plt.figure(figsize=(10, 5))
    series.plot(kind='bar')
    plt.title(title)
    plt.ylabel(ylabel)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(os.path.join(root_dir, filename))
    plt.close()

def visualize_feature_distributions(corr_df, root_dir):
    dist_dir = os.path.join(root_dir, "相关性分布图")
    os.makedirs(dist_dir, exist_ok=True)

    for feature in corr_df.columns:
        data = corr_df[feature].dropna()
        if data.empty:
            continue

        plt.figure(figsize=(8, 5))
        sns.boxplot(x=data, orient='h', color='skyblue')
        plt.axvline(data.mean(), color='red', linestyle='--', label=f'均值: {data.mean():.3f}')
        plt.axvline(data.median(), color='orange', linestyle='-', label=f'中位数: {data.median():.3f}')
        plt.title(f"{feature} 与 next_close 的相关性分布")
        plt.xlabel("相关系数")
        plt.legend()
        plt.tight_layout()
        plt.savefig(os.path.join(dist_dir, f"{feature}_相关性分布.png"))
        plt.close()

def summarize_and_plot(df, save_path, root_dir, threshold=0.3):
    mean_corr = df.mean().sort_values(ascending=False)
    strongest_feature_counts = df.idxmax(axis=1).value_counts()
    high_corr_counts = (df > threshold).sum().sort_values(ascending=False)

    summary_df = pd.DataFrame({
        '平均相关性': mean_corr,
        '作为最强因子的次数': strongest_feature_counts,
        f'相关性大于{threshold}的板块数': high_corr_counts
    }).fillna(0)

    summary_df['作为最强因子的次数'] = summary_df['作为最强因子的次数'].astype(int)
    summary_df[f'相关性大于{threshold}的板块数'] = summary_df[f'相关性大于{threshold}的板块数'].astype(int)
    summary_df = summary_df.sort_values(by='平均相关性', ascending=False)

    summary_df.to_csv(save_path, encoding='utf-8-sig')
    print(f"[完成] 统计汇总保存：{save_path}")

    plot_bar(summary_df['平均相关性'], '特征平均相关性', '相关系数', 'plot_平均相关性.png', root_dir)
    plot_bar(summary_df['作为最强因子的次数'], '特征成为最强因子的频数', '次数', 'plot_最强因子次数.png', root_dir)
    plot_bar(summary_df[f'相关性大于{threshold}的板块数'], '特征高相关板块数量', '数量', 'plot_高相关板块数.png', root_dir)
    print("[完成] 可视化图表生成完毕")

def main():
    data_dir = r"D:\mypython\download_stock_data\开盘啦情绪指标\data\kpl连扳天梯出现-合并涨停信息-板块日K"
    feature_list = [
        'log_最大连扳数',
        'winsor最大连扳数',
        'rolling_mean_7',
        'rolling_std_7',
        '中位偏离',
        '最大连扳数_winsor_99',
        '最大连扳数_clip10',
        '修正后最大连扳数',
        'volume',
        'turnover',
        '板块涨停数量',
        '板块最大封单',
        '最大连扳数'
    ]

    corr_save_path = os.path.join(data_dir, "..", "各板块连扳特征相关性结果汇总.csv")
    summary_save_path = os.path.join(data_dir, "..", "因子统计汇总.csv")
    uncorrelated_csv_path = os.path.join(data_dir, "..", "不相关板块相关性结果.csv")

    df_corrs, df_uncorr = analyze_all_files(data_dir, feature_list, uncorrelated_threshold=0.1)

    if df_corrs is not None:
        df_corrs.to_csv(corr_save_path, encoding='utf-8-sig')
        print(f"[完成] 各板块相关性结果保存：{corr_save_path}")

        summarize_and_plot(df_corrs, summary_save_path, os.path.join(data_dir, ".."))
        visualize_feature_distributions(df_corrs, os.path.join(data_dir, ".."))

        if df_uncorr is not None and not df_uncorr.empty:
            df_uncorr.to_csv(uncorrelated_csv_path, encoding='utf-8-sig')
            print(f"[完成] 不相关板块相关性结果保存：{uncorrelated_csv_path}")
        else:
            print("[提示] 没有发现不相关板块")

    else:
        print("[警告] 无有效数据被处理")

if __name__ == "__main__":
    main()

import pandas as pd
import numpy as np
from scipy.stats import pearsonr
from tslearn.metrics import dtw
import matplotlib.pyplot as plt
import seaborn as sns

def discretize_returns(df):
    """
    新增涨幅、离散符号列
    """
    import numpy as np

    def classify_return_vec(pct_array):
        # 先全部分箱，注意：0单独归为0，其它左开右闭
        bins = np.array([-np.inf, -0.10, -0.06, -0.03, -0.01, 0, 0.01, 0.03, 0.05, 0.10, np.inf])
        labels = np.array([-5, -4, -3, -2, -1, 99, 1, 2, 3, 4, 5])
        idx = np.digitize(pct_array, bins, right=True)
        code = labels[idx]
        code[pct_array == 0] = 0
        return code

    df = df.copy()
    df['datetime'] = pd.to_datetime(df['datetime'])
    df = df.sort_values('datetime')
    df['return'] = df['close'].pct_change()
    df['symbol_code'] = classify_return_vec(df['return'].values)
    df['year'] = df['datetime'].dt.year
    df['month'] = df['datetime'].dt.month
    return df

def analyze_monthly_similarity(df, corr_threshold=0.5, plot=True):
    """
    对每年每月的符号序列做相关性分析和DTW比对，并可视化相关性热力图
    """
    # 分年分月，转换为"month行, year列"的列表矩阵
    monthly_returns = df.groupby(['year', 'month'])['symbol_code'].apply(list).unstack(0)
    
    # 相关系数热力图（每月两两年比对均值）
    corr_mat = pd.DataFrame(index=monthly_returns.index, columns=monthly_returns.columns)
    for month in monthly_returns.index:
        data = monthly_returns.loc[month].dropna()
        years = data.index.tolist()
        for i, yi in enumerate(years):
            for j, yj in enumerate(years):
                if i == j:
                    corr_mat.loc[month, yi] = 1
                elif pd.notnull(corr_mat.loc[month, yj]):
                    continue
                else:
                    seq1, seq2 = np.array(data.loc[yi]), np.array(data.loc[yj])
                    minlen = min(len(seq1), len(seq2))
                    if minlen > 2:
                        corr, _ = pearsonr(seq1[:minlen], seq2[:minlen])
                        corr_mat.loc[month, yj] = corr
                        corr_mat.loc[month, yi] = corr
                    else:
                        corr_mat.loc[month, yj] = np.nan
                        corr_mat.loc[month, yi] = np.nan

    if plot:
        plt.figure(figsize=(10,6))
        sns.heatmap(corr_mat.astype(float), annot=True, fmt=".2f", cmap="coolwarm", center=0)
        plt.title("每月各年份涨幅符号序列相关系数")
        plt.ylabel("月份")
        plt.xlabel("年份")
        plt.show()

    # 相关性均值统计
    mean_corr = corr_mat.mean(axis=1)
    print("各月份相关系数均值：")
    print(mean_corr)
    
    # 相关性高的月份，用DTW进一步分析
    dtw_results = {}
    for month in mean_corr.index:
        if mean_corr.loc[month] >= corr_threshold:
            data = monthly_returns.loc[month].dropna()
            years = data.index.tolist()
            dtw_mat = pd.DataFrame(index=years, columns=years)
            for i, yi in enumerate(years):
                for j, yj in enumerate(years):
                    if i >= j:  # 只算上三角
                        continue
                    seq1, seq2 = np.array(data.loc[yi]), np.array(data.loc[yj])
                    # tslearn.metrics.dtw expects 1d-array
                    dist = dtw(seq1, seq2)
                    dtw_mat.loc[yi, yj] = dist
            dtw_results[month] = dtw_mat
            print(f"\n【{month}月】DTW距离矩阵：")
            print(dtw_mat)
    return mean_corr, dtw_results

# 使用示例
df = pd.read_csv(r"D:\mypython\download_stock_data\开盘啦情绪指标\data\kpl连扳天梯出现-合并涨停信息-板块日K\801001.csv")
df = discretize_returns(df)
mean_corr, dtw_results = analyze_monthly_similarity(df)

import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import jieba
import re
from collections import defaultdict
import pickle
import os

class NewsSimilarityFilter:
    def __init__(self, csv_path, similarity_threshold=0.7):
        self.csv_path = csv_path
        self.similarity_threshold = similarity_threshold
        self.vectorizer = None
        self.title_vectors = None
        self.titles = []
        self.processed_titles = []
        
    def preprocess_text(self, text):
        """文本预处理：去除特殊字符，分词"""
        if pd.isna(text):
            return ""
        
        # 去除特殊字符，保留中文、英文、数字
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s]', ' ', str(text))
        
        # 使用jieba分词
        words = jieba.cut(text.strip())
        
        # 过滤停用词和短词
        stop_words = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
        filtered_words = [word for word in words if len(word) > 1 and word not in stop_words]
        
        return ' '.join(filtered_words)
    
    def load_and_process_data(self, sample_size=None):
        """加载并处理CSV数据"""
        print("正在加载数据...")
        
        # 分块读取大文件
        chunk_size = 1000
        chunks = []
        
        try:
            for chunk in pd.read_csv(self.csv_path, chunksize=chunk_size, encoding='utf-8'):
                if 'title' in chunk.columns:
                    chunks.append(chunk[['id', 'title', '是否利好新闻']].dropna(subset=['title']))
                else:
                    print("警告：未找到title列")
                    return False
                    
                if sample_size and len(chunks) * chunk_size >= sample_size:
                    break
                    
        except UnicodeDecodeError:
            # 尝试其他编码
            for chunk in pd.read_csv(self.csv_path, chunksize=chunk_size, encoding='gbk'):
                if 'title' in chunk.columns:
                    chunks.append(chunk[['id', 'title', '是否利好新闻']].dropna(subset=['title']))
                    
                if sample_size and len(chunks) * chunk_size >= sample_size:
                    break
        
        if not chunks:
            print("错误：无法读取数据")
            return False
            
        # 合并所有块
        df = pd.concat(chunks, ignore_index=True)
        
        # 只保留中性新闻
        neutral_news = df[df['是否利好新闻'] == '中性']
        print(f"找到 {len(neutral_news)} 条中性新闻")
        
        # 提取标题
        self.titles = neutral_news['title'].tolist()
        
        # 预处理标题
        print("正在预处理标题...")
        self.processed_titles = [self.preprocess_text(title) for title in self.titles]
        
        # 过滤空标题
        valid_indices = [i for i, title in enumerate(self.processed_titles) if title.strip()]
        self.titles = [self.titles[i] for i in valid_indices]
        self.processed_titles = [self.processed_titles[i] for i in valid_indices]
        
        print(f"预处理完成，有效标题数量: {len(self.titles)}")
        return True
    
    def build_similarity_model(self):
        """构建TF-IDF向量化模型"""
        print("正在构建相似度模型...")
        
        # 使用TF-IDF向量化
        self.vectorizer = TfidfVectorizer(
            max_features=5000,  # 最大特征数
            ngram_range=(1, 2),  # 使用1-gram和2-gram
            min_df=2,  # 最小文档频率
            max_df=0.8  # 最大文档频率
        )
        
        # 训练并转换文本
        self.title_vectors = self.vectorizer.fit_transform(self.processed_titles)
        
        print("相似度模型构建完成")
    
    def find_similar_titles(self, new_title, top_k=5):
        """找到与新标题最相似的标题"""
        if self.vectorizer is None or self.title_vectors is None:
            print("错误：模型未训练")
            return []
        
        # 预处理新标题
        processed_new_title = self.preprocess_text(new_title)
        
        if not processed_new_title.strip():
            return []
        
        # 向量化新标题
        new_title_vector = self.vectorizer.transform([processed_new_title])
        
        # 计算余弦相似度
        similarities = cosine_similarity(new_title_vector, self.title_vectors).flatten()
        
        # 找到最相似的标题
        similar_indices = similarities.argsort()[-top_k-1:-1][::-1]  # 排除自身
        
        results = []
        for idx in similar_indices:
            if similarities[idx] >= self.similarity_threshold:
                results.append({
                    'title': self.titles[idx],
                    'similarity': similarities[idx],
                    'index': idx
                })
        
        return results
    
    def is_similar_to_existing(self, new_title):
        """判断新标题是否与现有标题相似"""
        similar_titles = self.find_similar_titles(new_title, top_k=1)
        return len(similar_titles) > 0
    
    def save_model(self, model_path):
        """保存模型"""
        model_data = {
            'vectorizer': self.vectorizer,
            'title_vectors': self.title_vectors,
            'titles': self.titles,
            'processed_titles': self.processed_titles,
            'similarity_threshold': self.similarity_threshold
        }
        
        with open(model_path, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"模型已保存到: {model_path}")
    
    def load_model(self, model_path):
        """加载模型"""
        if not os.path.exists(model_path):
            print(f"模型文件不存在: {model_path}")
            return False
        
        with open(model_path, 'rb') as f:
            model_data = pickle.load(f)
        
        self.vectorizer = model_data['vectorizer']
        self.title_vectors = model_data['title_vectors']
        self.titles = model_data['titles']
        self.processed_titles = model_data['processed_titles']
        self.similarity_threshold = model_data['similarity_threshold']
        
        print(f"模型已从 {model_path} 加载")
        return True
    
    def analyze_keywords(self, top_n=20):
        """分析关键词"""
        if self.vectorizer is None:
            print("错误：模型未训练")
            return
        
        # 获取特征名称
        feature_names = self.vectorizer.get_feature_names_out()
        
        # 计算每个词的平均TF-IDF分数
        mean_scores = np.array(self.title_vectors.mean(axis=0)).flatten()
        
        # 获取top关键词
        top_indices = mean_scores.argsort()[-top_n:][::-1]
        
        print(f"\n中性新闻标题中的Top {top_n} 关键词:")
        for i, idx in enumerate(top_indices, 1):
            print(f"{i:2d}. {feature_names[idx]:15s} (分数: {mean_scores[idx]:.4f})")


def main():
    # 文件路径
    csv_path = r"D:\code\download_stock_data\同花顺新闻\同花顺红字新闻训练_新闻明细_updated.csv"
    model_path = "news_similarity_model.pkl"
    
    # 创建过滤器实例
    filter_system = NewsSimilarityFilter(csv_path, similarity_threshold=0.6)
    
    # 检查是否存在已训练的模型
    if os.path.exists(model_path):
        print("发现已存在的模型，正在加载...")
        if filter_system.load_model(model_path):
            print("模型加载成功！")
        else:
            print("模型加载失败，重新训练...")
            # 加载和处理数据
            if filter_system.load_and_process_data():
                # 构建模型
                filter_system.build_similarity_model()
                # 保存模型
                filter_system.save_model(model_path)
    else:
        print("未发现已训练的模型，开始训练...")
        # 加载和处理数据
        if filter_system.load_and_process_data():
            # 构建模型
            filter_system.build_similarity_model()
            # 保存模型
            filter_system.save_model(model_path)
        else:
            print("数据加载失败")
            return
    
    # 分析关键词
    filter_system.analyze_keywords()
    
    # 测试相似度检测
    print("\n=== 相似度检测测试 ===")
    
    # 测试新标题
    test_titles = [
        "上证指数跌幅扩大至2%",
        "深证成指今日上涨1.5%",
        "贵州茅台股价波动较大",
        "新能源汽车板块表现强势"
    ]
    
    for test_title in test_titles:
        print(f"\n测试标题: {test_title}")
        similar_titles = filter_system.find_similar_titles(test_title, top_k=3)
        
        if similar_titles:
            print("相似标题:")
            for i, item in enumerate(similar_titles, 1):
                print(f"  {i}. {item['title']} (相似度: {item['similarity']:.3f})")
        else:
            print("  未找到相似标题")
        
        # 判断是否应该过滤
        should_filter = filter_system.is_similar_to_existing(test_title)
        print(f"  建议过滤: {'是' if should_filter else '否'}")


if __name__ == "__main__":
    main()
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import jieba
import re
import pickle
import os
from collections import Counter

# --- GPU 支持 --- >
try:
    import cupy
    import cudf
    from cuml.linear_model import LogisticRegression as cuLogisticRegression
    from cuml.ensemble import RandomForestClassifier as cuRandomForestClassifier
    from cuml.svm import SVC as cuSVC
    GPU_AVAILABLE = True
    print("成功导入cuML和cuPy，GPU加速已启用。")
except ImportError:
    GPU_AVAILABLE = False
    print("警告：未能导入cuML或cuPy。将仅使用CPU进行计算。")
    print("如需GPU加速，请安装RAPIDS cuML库: https://rapids.ai/start.html")
# <--- GPU 支持 ---

# 始终导入sklearn作为备用
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC

class NewsClassificationModel:
    def __init__(self, csv_path, use_gpu=False):
        self.csv_path = csv_path
        self.use_gpu = use_gpu and GPU_AVAILABLE
        if self.use_gpu:
            print("配置为使用GPU加速。")
        else:
            print("配置为使用CPU。")
        self.df = None
        self.vectorizer = None
        self.models = {}
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        self.train_indices = None
        self.test_indices = None
        self.X_pred = None
        self.y_pred = None
        self.pred_indices = None
        self.top_neutral_features = []
        self.top_non_neutral_features = []
        
    def preprocess_text(self, text):
        """
        文本预处理：去除特殊字符，进行分词
        """
        if pd.isna(text):
            return ""
        
        # 去除特殊字符，只保留中文、英文、数字
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s]', '', str(text))
        
        # 使用jieba分词
        words = jieba.cut(text)
        
        # 过滤停用词和单字符
        stop_words = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
        filtered_words = [word for word in words if len(word) > 1 and word not in stop_words]
        
        return ' '.join(filtered_words)
    
    def load_and_process_data(self):
        """
        加载和预处理数据
        """
        print("正在加载数据...")
        self.df = pd.read_csv(self.csv_path, encoding='utf-8')
        
        print(f"原始数据形状: {self.df.shape}")
        print(f"列名: {list(self.df.columns)}")
        
        # 检查数据
        if 'title' not in self.df.columns:
            raise ValueError("CSV文件中没有找到'title'列")
        
        # 删除空值
        self.df = self.df.dropna(subset=['title'])
        print(f"删除空值后数据形状: {self.df.shape}")
        
        # 预处理文本
        print("正在进行文本预处理...")
        self.df['processed_title'] = self.df['title'].apply(self.preprocess_text)
        
        # 删除预处理后为空的行
        self.df = self.df[self.df['processed_title'].str.len() > 0]
        print(f"预处理后数据形状: {self.df.shape}")
        
        # 创建标签：假设红色新闻为非中性(1)，其他为中性(0)
        if '新闻颜色' in self.df.columns:
            self.df['label'] = (self.df['新闻颜色'] == '红色').astype(int)
            print(f"标签分布:\n{self.df['label'].value_counts()}")
        else:
            print("警告：没有找到'新闻颜色'列，将使用随机标签进行演示")
            self.df['label'] = np.random.randint(0, 2, size=len(self.df))
        
        # 基本统计
        print(f"\n数据统计:")
        print(f"中性新闻数量: {sum(self.df['label'] == 0)}")
        print(f"非中性新闻数量: {sum(self.df['label'] == 1)}")
        
        # 显示一些样本
        print("\n样本数据:")
        for i in range(min(5, len(self.df))):
            print(f"{i+1}. 原文: {self.df.iloc[i]['title'][:50]}...")
            print(f"   处理后: {self.df.iloc[i]['processed_title'][:50]}...")
            print(f"   标签: {self.df.iloc[i]['label']}\n")
    
    def analyze_word_combinations(self, top_n=50):
        """
        分析词语组合模式
        """
        print("\n=== 词语组合分析 ===")
        
        # 分析中性和非中性新闻的词语特征
        neutral_texts = self.df[self.df['label'] == 0]['processed_title'].tolist()
        non_neutral_texts = self.df[self.df['label'] == 1]['processed_title'].tolist()
        
        # 统计词频
        def get_word_freq(texts):
            all_words = []
            for text in texts:
                all_words.extend(text.split())
            return Counter(all_words)
        
        neutral_words = get_word_freq(neutral_texts)
        non_neutral_words = get_word_freq(non_neutral_texts)
        
        print(f"\n中性新闻高频词 (前{top_n}个):")
        for word, count in neutral_words.most_common(top_n):
            print(f"{word}: {count}")
        
        print(f"\n非中性新闻高频词 (前{top_n}个):")
        for word, count in non_neutral_words.most_common(top_n):
            print(f"{word}: {count}")
        
        # 分析二元词组
        def get_bigram_freq(texts):
            bigrams = []
            for text in texts:
                words = text.split()
                for i in range(len(words) - 1):
                    bigrams.append(f"{words[i]} {words[i+1]}")
            return Counter(bigrams)
        
        neutral_bigrams = get_bigram_freq(neutral_texts)
        non_neutral_bigrams = get_bigram_freq(non_neutral_texts)
        
        print(f"\n中性新闻高频二元词组 (前{min(20, top_n)}个):")
        for bigram, count in neutral_bigrams.most_common(min(20, top_n)):
            print(f"{bigram}: {count}")
        
        print(f"\n非中性新闻高频二元词组 (前{min(20, top_n)}个):")
        for bigram, count in non_neutral_bigrams.most_common(min(20, top_n)):
            print(f"{bigram}: {count}")
    
    def prepare_features(self):
        """
        准备特征
        """
        print("\n正在准备特征...")
        
        # 使用TF-IDF向量化，包括1-gram, 2-gram, 3-gram
        self.vectorizer = TfidfVectorizer(
            max_features=5000,  # 最多5000个特征
            ngram_range=(1, 3),  # 1-3元词组
            min_df=2,  # 至少出现2次
            max_df=0.95  # 最多出现在95%的文档中
        )
        
        # 转换文本为特征向量
        X = self.vectorizer.fit_transform(self.df['processed_title'])
        y = self.df['label'].values
        
        print(f"特征矩阵形状: {X.shape}")
        print(f"特征词汇数量: {len(self.vectorizer.get_feature_names_out())}")
        
        # 划分训练集和测试集
        indices = np.arange(X.shape[0])
        # 划分训练集、测试集和预测集
        # 首先，分出15%作为最终的“预测集”
        X_temp, self.X_pred, y_temp, self.y_pred, indices_temp, self.pred_indices = train_test_split(
            X, y, indices, test_size=0.15, random_state=42, stratify=y
        )

        # 然后，将剩余的85%数据按大约82/18的比例划分为训练集和测试集（相对于原始数据的70%和15%）
        self.X_train, self.X_test, self.y_train, self.y_test, self.train_indices, self.test_indices = train_test_split(
            X_temp, y_temp, indices_temp, test_size=0.18, random_state=42, stratify=y_temp
        )
        
        print(f"总样本数: {X.shape[0]}")
        print(f"训练集形状: {self.X_train.shape}")
        print(f"测试集形状: {self.X_test.shape}")
        print(f"预测集形状: {self.X_pred.shape}")

        if self.use_gpu:
            print("\n检测到使用GPU，正在将数据转换为cupy数组...")
            self.X_train = cupy.sparse.csr_matrix(self.X_train)
            self.X_test = cupy.sparse.csr_matrix(self.X_test)
            self.X_pred = cupy.sparse.csr_matrix(self.X_pred)
            self.y_train = cupy.array(self.y_train)
            self.y_test = cupy.array(self.y_test)
            self.y_pred = cupy.array(self.y_pred)
            print("数据转换完成。")
    
    def train_models(self):
        """
        训练多个模型
        """
        print("\n正在训练模型...")
        
        if self.use_gpu:
            print("使用 GPU (cuML) 模型进行训练")
            models_to_train = {
                'LogisticRegression': cuLogisticRegression(random_state=42, max_iter=1000),
                'RandomForest': cuRandomForestClassifier(n_estimators=100, random_state=42),
                'SVM': cuSVC(kernel='linear', random_state=42, probability=True)
            }
        else:
            print("使用 CPU (scikit-learn) 模型进行训练")
            models_to_train = {
                'LogisticRegression': LogisticRegression(random_state=42, max_iter=1000),
                'RandomForest': RandomForestClassifier(n_estimators=100, random_state=42),
                'SVM': SVC(kernel='linear', random_state=42, probability=True)
            }
        
        # 训练每个模型
        for name, model in models_to_train.items():
            print(f"\n训练 {name}...")
            model.fit(self.X_train, self.y_train)
            
            # 预测
            train_pred = model.predict(self.X_train)
            test_pred = model.predict(self.X_test)
            
            # 计算准确率
            train_acc = accuracy_score(self.y_train, train_pred)
            test_acc = accuracy_score(self.y_test, test_pred)
            
            print(f"{name} - 训练准确率: {train_acc:.4f}, 测试准确率: {test_acc:.4f}")
            
            # 保存模型
            self.models[name] = {
                'model': model,
                'train_accuracy': train_acc,
                'test_accuracy': test_acc,
                'train_predictions': train_pred,
                'test_predictions': test_pred
            }
        
        # 选择最佳模型
        best_model_name = max(self.models.keys(), key=lambda x: self.models[x]['test_accuracy'])
        print(f"\n最佳模型: {best_model_name} (测试准确率: {self.models[best_model_name]['test_accuracy']:.4f})")
        
        return best_model_name
    
    def evaluate_model(self):
        """
        评估模型性能
        """
        print("\n=== 模型评估 ===")

        # 为评估准备numpy格式的数据
        y_test_np = cupy.asnumpy(self.y_test) if self.use_gpu else self.y_test
        
        for name, model_info in self.models.items():
            print(f"\n{name} 详细评估:")
            print("-" * 50)
            
            # 分类报告
            test_pred = model_info['test_predictions']
            test_pred_np = cupy.asnumpy(test_pred) if self.use_gpu else test_pred

            print("分类报告:")
            print(classification_report(y_test_np, test_pred_np, 
                                      target_names=['中性', '非中性']))
            
            # 混淆矩阵
            print("混淆矩阵:")
            cm = confusion_matrix(y_test_np, test_pred_np)
            print(cm)

            # 交叉验证 (仅在CPU模式下运行，因为cuML与sklearn.cross_val_score不兼容)
            if not self.use_gpu:
                try:
                    from sklearn.model_selection import cross_val_score
                    cv_scores = cross_val_score(model_info['model'], self.X_train, self.y_train, cv=5)
                    print(f"5折交叉验证平均准确率: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
                except Exception as e:
                    print(f"交叉验证失败: {e}")
            else:
                print("提示: 在GPU模式下跳过交叉验证以保证兼容性。")
    
    def predict_on_holdout_set(self):
        """
        在独立的预测集上进行最终预测和评估
        """
        if self.X_pred is None or self.y_pred is None:
            print("\n预测集不存在，请先运行 prepare_features()。")
            return

        print("\n=== 在独立预测集上的最终检验 ===")
        best_model_name = max(self.models.keys(), key=lambda x: self.models[x]['test_accuracy'])
        best_model = self.models[best_model_name]['model']

        # 进行预测
        predictions = best_model.predict(self.X_pred)

        # 为评估准备numpy格式的数据
        y_pred_np = cupy.asnumpy(self.y_pred) if self.use_gpu else self.y_pred
        predictions_np = cupy.asnumpy(predictions) if self.use_gpu else predictions

        # 评估性能
        accuracy = accuracy_score(y_pred_np, predictions_np)
        print(f"\n在 {self.X_pred.shape[0]} 条独立预测样本上的最终准确率: {accuracy:.4f}")

        print(f"\n--- 最佳模型 ({best_model_name}) 在独立预测集上的最终评估 ---")
        print(classification_report(y_pred_np, predictions_np, target_names=['中性', '非中性']))

        print("混淆矩阵:")
        print(confusion_matrix(y_pred_np, predictions_np))
    
    def extract_top_neutral_features(self, top_n=300):
        """
        提取最能识别中性新闻的特征
        """
        print(f"\n=== 提取前{top_n}个中性特征 ===")
        
        # 使用逻辑回归模型的系数
        if 'LogisticRegression' in self.models:
            model = self.models['LogisticRegression']['model']
            feature_names = self.vectorizer.get_feature_names_out()
            coefficients = model.coef_[0]
            
            # 创建特征-系数对
            feature_coef_pairs = list(zip(feature_names, coefficients))
            
            # 按系数绝对值排序，但分别提取正负系数
            positive_features = [(name, coef) for name, coef in feature_coef_pairs if coef > 0]
            negative_features = [(name, coef) for name, coef in feature_coef_pairs if coef < 0]
            
            # 按系数绝对值排序
            positive_features.sort(key=lambda x: abs(x[1]), reverse=True)
            negative_features.sort(key=lambda x: abs(x[1]), reverse=True)
            
            # 提取前top_n个正系数特征（倾向于中性）
            self.top_neutral_features = positive_features[:top_n]
            # 提取前top_n个负系数特征（倾向于非中性）
            self.top_non_neutral_features = negative_features[:top_n]
            
            print(f"提取了 {len(self.top_neutral_features)} 个中性特征")
            print(f"提取了 {len(self.top_non_neutral_features)} 个非中性特征")
            
        elif 'RandomForest' in self.models:
            # 使用随机森林的特征重要性
            model = self.models['RandomForest']['model']
            feature_names = self.vectorizer.get_feature_names_out()
            importances = model.feature_importances_
            
            # 创建特征-重要性对并排序
            feature_importance_pairs = list(zip(feature_names, importances))
            feature_importance_pairs.sort(key=lambda x: x[1], reverse=True)
            
            # 取前top_n个
            self.top_neutral_features = feature_importance_pairs[:top_n]
            
            print(f"提取了 {len(self.top_neutral_features)} 个重要特征")
        
        else:
            print("没有可用的模型来提取特征")
            return
        
        # 显示前20个特征
        print(f"\n前20个中性新闻特征词语/词组:")
        for i, (word, coef) in enumerate(self.top_neutral_features[:20], 1):
            word_type = "词组" if " " in word else "单词"
            print(f"{i:2d}. {word:20s} ({word_type}, 系数: {coef:.4f})")
    
    def save_features_to_file(self, filename="top_500_neutral_features.txt"):
        """
        将特征保存到文件
        """
        if not self.top_neutral_features:
            print("没有特征可保存，请先运行 extract_top_neutral_features()")
            return
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("中性新闻特征词语/词组\n")
            f.write("=" * 50 + "\n")
            f.write(f"总数: {len(self.top_neutral_features)}\n")
            f.write("=" * 50 + "\n\n")
            
            # 分类保存
            single_words = []
            bigrams = []
            trigrams = []
            
            for word, coef in self.top_neutral_features:
                word_count = len(word.split())
                if word_count == 1:
                    single_words.append((word, coef))
                elif word_count == 2:
                    bigrams.append((word, coef))
                else:
                    trigrams.append((word, coef))
            
            # 保存单词
            if single_words:
                f.write(f"单词 ({len(single_words)}个):\n")
                f.write("-" * 30 + "\n")
                for i, (word, coef) in enumerate(single_words, 1):
                    f.write(f"{i:3d}. {word:20s} (系数: {coef:.4f})\n")
                f.write("\n")
            
            # 保存二元词组
            if bigrams:
                f.write(f"二元词组 ({len(bigrams)}个):\n")
                f.write("-" * 30 + "\n")
                for i, (word, coef) in enumerate(bigrams, 1):
                    f.write(f"{i:3d}. {word:20s} (系数: {coef:.4f})\n")
                f.write("\n")
            
            # 保存三元词组
            if trigrams:
                f.write(f"三元词组 ({len(trigrams)}个):\n")
                f.write("-" * 30 + "\n")
                for i, (word, coef) in enumerate(trigrams, 1):
                    f.write(f"{i:3d}. {word:20s} (系数: {coef:.4f})\n")
        
        print(f"特征已保存到: {filename}")
    
    def iterative_neutral_feature_extraction(self, max_rounds=10, exclude_per_round=10, min_accuracy=0.6, top_k_per_round=50):
        """
        多轮迭代中性特征提取
        
        参数:
        - max_rounds: 最大训练轮数
        - exclude_per_round: 每轮剔除的词语数量
        - min_accuracy: 最低准确率阈值
        - top_k_per_round: 每轮提取的特征数量
        """
        print(f"\n=== 开始多轮迭代中性特征提取 ===")
        print(f"最大轮数: {max_rounds}")
        print(f"每轮剔除: {exclude_per_round} 个词语")
        print(f"最低准确率: {min_accuracy}")
        print(f"每轮提取: {top_k_per_round} 个特征")
        
        all_features = []  # 存储所有轮次的特征
        excluded_features = set()  # 已排除的特征
        round_results = []  # 每轮的结果
        
        for round_num in range(1, max_rounds + 1):
            print(f"\n{'='*20} 第 {round_num} 轮 {'='*20}")
            print(f"当前已排除特征数: {len(excluded_features)}")
            
            # 准备过滤后的特征
            try:
                X_train_filtered, X_test_filtered, vectorizer_filtered = self._prepare_filtered_features(excluded_features)
                
                # 检查剩余特征数量
                remaining_features = X_train_filtered.shape[1]
                print(f"剩余特征数: {remaining_features}")
                
                if remaining_features < 100:  # 如果剩余特征太少，停止训练
                    print("剩余特征数量过少，停止训练")
                    break
                
                # 训练模型
                model = LogisticRegression(random_state=42, max_iter=1000)
                model.fit(X_train_filtered, self.y_train)
                
                # 评估模型
                test_pred = model.predict(X_test_filtered)
                accuracy = accuracy_score(self.y_test, test_pred)
                print(f"当前轮次准确率: {accuracy:.4f}")
                
                # 检查准确率阈值
                if accuracy < min_accuracy:
                    print(f"准确率 {accuracy:.4f} 低于阈值 {min_accuracy}，停止训练")
                    break
                
                # 提取当前轮次的中性特征
                round_features = self._extract_round_neutral_features(model, vectorizer_filtered, top_k_per_round)
                
                if not round_features:
                    print("未找到中性特征，停止训练")
                    break
                
                # 记录结果
                round_result = {
                    'round': round_num,
                    'accuracy': accuracy,
                    'features': round_features,
                    'excluded_count': len(excluded_features)
                }
                round_results.append(round_result)
                all_features.extend(round_features)
                
                # 显示当前轮次的特征
                print(f"\n第 {round_num} 轮发现的中性特征:")
                for i, feature_info in enumerate(round_features[:10], 1):  # 只显示前10个
                    word = feature_info['word']
                    coef = feature_info['coefficient']
                    word_type = "词组" if " " in word else "单词"
                    print(f"{i:2d}. {word:20s} ({word_type}, 系数: {coef:.4f})")
                
                # 排除当前轮次发现的强特征
                features_to_exclude = [f['word'] for f in round_features[:exclude_per_round]]
                excluded_features.update(features_to_exclude)
                print(f"本轮排除特征: {features_to_exclude[:5]}{'...' if len(features_to_exclude) > 5 else ''}")
                
            except Exception as e:
                print(f"第 {round_num} 轮训练出错: {str(e)}")
                break
        
        # 保存结果
        if all_features:
            self._save_iterative_results(all_features, round_results)
            print(f"\n=== 多轮迭代完成 ===")
            print(f"总轮数: {len(round_results)}")
            print(f"发现特征总数: {len(all_features)}")
            print(f"去重后特征数: {len(set(f['word'] for f in all_features))}")
        else:
            print("未发现任何特征")
        
        return {
            'all_features': all_features,
            'round_results': round_results,
            'total_rounds': len(round_results)
        }
    
    def _prepare_filtered_features(self, excluded_features):
        """
        准备过滤后的特征
        """
        # 获取原始特征名称
        original_features = self.vectorizer.get_feature_names_out()
        
        # 过滤掉排除的特征
        remaining_features = [f for f in original_features if f not in excluded_features]
        
        if len(remaining_features) == 0:
            raise ValueError("所有特征都被排除了")
        
        print(f"原始特征数: {len(original_features)}, 剩余特征数: {len(remaining_features)}")
        
        # 创建新的向量化器，只使用剩余的特征
        vectorizer_filtered = TfidfVectorizer(
            vocabulary=remaining_features,
            ngram_range=(1, 3),
            min_df=1  # 降低最小文档频率要求
        )
        
        # 使用保存的索引获取正确的文本数据
        train_texts = self.df['processed_title'].iloc[self.train_indices]
        test_texts = self.df['processed_title'].iloc[self.test_indices]

        # 重新向量化
        X_train_filtered = vectorizer_filtered.fit_transform(train_texts)
        X_test_filtered = vectorizer_filtered.transform(test_texts)
        
        return X_train_filtered, X_test_filtered, vectorizer_filtered
    
    def _extract_round_neutral_features(self, model, vectorizer, top_k):
        """
        提取当前轮次的中性特征
        """
        feature_names = vectorizer.get_feature_names_out()
        coefficients = model.coef_[0]
        
        # 只提取正系数的特征（倾向于中性的特征）
        positive_features = []
        for name, coef in zip(feature_names, coefficients):
            if coef > 0:  # 只要正系数
                positive_features.append({
                    'word': name,
                    'coefficient': coef,
                    'abs_coefficient': abs(coef)
                })
        
        # 按系数绝对值排序
        positive_features.sort(key=lambda x: x['abs_coefficient'], reverse=True)
        
        # 返回前top_k个
        return positive_features[:top_k]
    
    def _save_iterative_results(self, all_features, round_results):
        """
        保存多轮迭代的结果
        """
        # 保存所有特征到文件
        filename = "iterative_neutral_features.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("多轮迭代中性特征提取结果\n")
            f.write("=" * 60 + "\n")
            f.write(f"总轮数: {len(round_results)}\n")
            f.write(f"总特征数: {len(all_features)}\n")
            f.write("=" * 60 + "\n\n")
            
            # 按轮次保存
            for round_result in round_results:
                round_num = round_result['round']
                accuracy = round_result['accuracy']
                features = round_result['features']
                
                f.write(f"第 {round_num} 轮 (准确率: {accuracy:.4f}):\n")
                f.write("-" * 40 + "\n")
                
                for i, feature_info in enumerate(features, 1):
                    word = feature_info['word']
                    coef = feature_info['coefficient']
                    word_type = "词组" if " " in word else "单词"
                    f.write(f"{i:3d}. {word:25s} ({word_type}, 系数: {coef:.4f})\n")
                
                f.write("\n")
        
        print(f"\n迭代结果已保存到: {filename}")
        
        # 保存汇总的最佳特征
        summary_filename = "top_iterative_neutral_features.txt"
        # 去重并按系数排序
        unique_features = {}
        for feature in all_features:
            word = feature['word']
            if word not in unique_features or feature['abs_coefficient'] > unique_features[word]['abs_coefficient']:
                unique_features[word] = feature
        
        sorted_unique = sorted(unique_features.values(), key=lambda x: x['abs_coefficient'], reverse=True)
        
        with open(summary_filename, 'w', encoding='utf-8') as f:
            f.write("多轮迭代发现的最佳中性特征汇总\n")
            f.write("=" * 60 + "\n")
            f.write(f"去重后特征数: {len(sorted_unique)}\n")
            f.write("=" * 60 + "\n\n")
            
            for i, feature_info in enumerate(sorted_unique, 1):
                word = feature_info['word']
                coef = feature_info['coefficient']
                word_type = "词组" if " " in word else "单词"
                f.write(f"{i:3d}. {word:25s} ({word_type}, 系数: {coef:.4f})\n")
        
        print(f"特征汇总已保存到: {summary_filename}")
        
        # 只保留一次打印，删除重复的print语句
        if hasattr(self, 'top_neutral_features') and self.top_neutral_features:
            print(f"\n前{len(self.top_neutral_features)}个中性新闻特征词语/词组:")
            for i, (word, coef) in enumerate(self.top_neutral_features, 1):
                word_type = "词组" if " " in word else "单词"
                print(f"{i:3d}. {word:25s} ({word_type}, 系数: {coef:.4f})")
    
    def predict_news_sentiment(self, news_title):
        """
        预测新闻情感倾向
        """
        if not self.models or not self.vectorizer:
            print("模型未训练，请先运行完整的训练流程")
            return None
        
        # 预处理输入文本
        processed_text = self.preprocess_text(news_title)
        
        # 向量化
        text_vector = self.vectorizer.transform([processed_text])
        if self.use_gpu:
            text_vector = cupy.sparse.csr_matrix(text_vector)
        
        # 使用最佳模型预测
        best_model_name = max(self.models.keys(), key=lambda x: self.models[x]['test_accuracy'])
        model = self.models[best_model_name]['model']
        
        # 预测概率
        proba = model.predict_proba(text_vector)
        prediction = model.predict(text_vector)

        if self.use_gpu:
            proba = cupy.asnumpy(proba)
            prediction = cupy.asnumpy(prediction)

        proba = proba[0]
        prediction = prediction[0]
        
        result = {
            'original_title': news_title,
            'processed_title': processed_text,
            'prediction': '中性' if prediction == 0 else '非中性',
            'confidence': max(proba),
            'probabilities': {
                '中性': proba[0],
                '非中性': proba[1]
            },
            'model_used': best_model_name
        }
        
        return result
    
    def save_model(self, filename="news_classification_model.pkl"):
        """
        保存训练好的模型
        """
        model_data = {
            'vectorizer': self.vectorizer,
            'models': self.models,
            'top_neutral_features': self.top_neutral_features,
            'top_non_neutral_features': self.top_non_neutral_features
        }
        
        with open(filename, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"模型已保存到: {filename}")
    
    def load_model(self, filename="news_classification_model.pkl"):
        """
        加载训练好的模型
        """
        try:
            with open(filename, 'rb') as f:
                model_data = pickle.load(f)
            
            self.vectorizer = model_data['vectorizer']
            self.models = model_data['models']
            self.top_neutral_features = model_data.get('top_neutral_features', [])
            self.top_non_neutral_features = model_data.get('top_non_neutral_features', [])
            
            print(f"模型已从 {filename} 加载")
            return True
        except FileNotFoundError:
            print(f"模型文件 {filename} 不存在")
            return False
        except Exception as e:
            print(f"加载模型时出错: {str(e)}")
            return False

def main():
    """
    主函数
    """
    print("=== 新闻分类模型训练系统 ===")
    
    # 数据文件路径
    csv_path = r"D:\code\download_stock_data\同花顺新闻\同花顺红字新闻训练_新闻明细_updated.csv"
    
    # 检查文件是否存在
    if not os.path.exists(csv_path):
        print(f"错误: 数据文件 {csv_path} 不存在")
        print("请确保数据文件在当前目录下")
        return
    
    # --- 使用配置 ---
    # 如果希望使用GPU加速，请设置为True。前提是已正确安装cuML环境。
    USE_GPU_ACCELERATION = True
    # -----------------

    try:
        # 创建模型实例
        model = NewsClassificationModel(csv_path, use_gpu=USE_GPU_ACCELERATION)
        
        # 1. 加载和预处理数据
        print("\n步骤1: 加载和预处理数据")
        model.load_and_process_data()
        
        # 2. 分析词语组合
        print("\n步骤2: 分析词语组合")
        model.analyze_word_combinations()
        

        
        # 4. 准备特征
        print("\n步骤4: 准备特征")
        model.prepare_features()
        
        # 5. 训练模型
        print("\n步骤5: 训练模型")
        best_model = model.train_models()
        
        # 6. 评估模型
        print("\n步骤6: 评估模型")
        model.evaluate_model()

        # 在独立的预测集上进行最终检验
        model.predict_on_holdout_set()
        
        # 7. 提取中性特征
        print("\n步骤7: 提取中性特征")
        model.extract_top_neutral_features(top_n=300)
        
        # 8. 多轮迭代特征提取
        print("\n步骤8: 多轮迭代特征提取")
        iterative_results = model.iterative_neutral_feature_extraction(
            max_rounds=5,
            exclude_per_round=10,
            min_accuracy=0.6,
            top_k_per_round=50
        )
        
        # 9. 保存最终迭代特征结果到文件
        print("\n步骤9: 保存最终特征")
        # 多轮迭代已经在方法内部保存了详细结果，这里可以保存汇总的最佳特征
        if iterative_results and 'best_features' in iterative_results:
            with open("final_neutral_features.txt", "w", encoding="utf-8") as f:
                f.write("=== 多轮迭代最终特征汇总 ===\n\n")
                for feature in iterative_results['best_features']:
                    f.write(f"{feature}\n")
            print(f"已保存 {len(iterative_results['best_features'])} 个最终特征到 final_neutral_features.txt")
        
        # 10. 保存模型
        print("\n步骤10: 保存模型")
        model.save_model()
        
        # 11. 测试预测功能
        print("\n步骤11: 测试预测功能")
        test_titles = [
            "公司发布2023年年度报告",
            "股价暴涨200%！机构疯狂买入",
            "董事会决议公告",
            "重大利好消息！涨停板打开"
        ]
        
        for title in test_titles:
            result = model.predict_news_sentiment(title)
            if result:
                print(f"\n标题: {result['original_title']}")
                print(f"预测: {result['prediction']} (置信度: {result['confidence']:.4f})")
                print(f"概率分布: 中性={result['probabilities']['中性']:.4f}, 非中性={result['probabilities']['非中性']:.4f}")
        
        print("\n=== 训练完成 ===")
        print(f"最佳模型: {best_model}")
        print(f"模型文件: news_classification_model.pkl")
        print(f"特征文件: top_300_neutral_features.txt")
        print(f"迭代结果: iterative_neutral_features.txt")
        
    except Exception as e:
        print(f"\n训练过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
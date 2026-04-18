"""
文本处理工具函数
"""
import re
from typing import List, Optional


def clean_text(text: str) -> str:
    """
    清理文本，移除多余空白和特殊字符
    
    Args:
        text: 原始文本
        
    Returns:
        清理后的文本
    """
    if not text:
        return ""
    
    # 移除多余的空白字符
    text = re.sub(r'\s+', ' ', text)
    
    # 移除特殊字符（保留中文、英文、数字、常用标点）
    text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s，。！？、；：""''（）《》【】\-\.\,\!\?\:\;\(\)\[\]]', '', text)
    
    # 移除多余的空行
    text = re.sub(r'\n\s*\n', '\n', text)
    
    return text.strip()


def extract_date(text: str) -> List[str]:
    """
    从文本中提取日期
    
    Args:
        text: 文本内容
        
    Returns:
        日期列表
    """
    dates = []
    
    # 匹配各种日期格式
    patterns = [
        r'\d{4}年\d{1,2}月\d{1,2}日',  # 2023年1月1日
        r'\d{4}年\d{1,2}月',            # 2023年1月
        r'\d{4}年',                     # 2023年
        r'\d{4}-\d{1,2}-\d{1,2}',       # 2023-01-01
        r'\d{4}/\d{1,2}/\d{1,2}',       # 2023/01/01
        r'\d{4}\.\d{1,2}\.\d{1,2}',     # 2023.01.01
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text)
        dates.extend(matches)
    
    return list(set(dates))  # 去重


def extract_money(text: str) -> List[str]:
    """
    从文本中提取金额
    
    Args:
        text: 文本内容
        
    Returns:
        金额列表
    """
    money = []
    
    # 匹配各种金额格式
    patterns = [
        r'\d+\.?\d*\s*[万亿千百]?元',           # 100万元、1000元
        r'\d+\.?\d*\s*[万亿千百]',              # 100万、1000
        r'[￥$]\s*\d+\.?\d*',                   # ￥100、$100
        r'\d+\.?\d*\s*美元',                    # 100美元
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text)
        money.extend(matches)
    
    return list(set(money))  # 去重


def split_sentences(text: str) -> List[str]:
    """
    将文本分割成句子
    
    Args:
        text: 文本内容
        
    Returns:
        句子列表
    """
    # 按照中文句号、问号、感叹号分割
    sentences = re.split(r'[。！？\.\!\?]+', text)
    
    # 过滤空句子
    sentences = [s.strip() for s in sentences if s.strip()]
    
    return sentences


def extract_keywords(text: str, top_k: int = 10) -> List[str]:
    """
    提取文本关键词（简单版本，基于词频）
    
    Args:
        text: 文本内容
        top_k: 返回前k个关键词
        
    Returns:
        关键词列表
    """
    import jieba
    from collections import Counter
    
    # 分词
    words = jieba.lcut(text)
    
    # 过滤停用词和短词
    stopwords = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
    words = [w for w in words if len(w) > 1 and w not in stopwords]
    
    # 统计词频
    word_counts = Counter(words)
    
    # 返回top_k个高频词
    return [word for word, count in word_counts.most_common(top_k)]


def normalize_entity(entity: str, entity_type: str) -> str:
    """
    标准化实体名称
    
    Args:
        entity: 实体名称
        entity_type: 实体类型
        
    Returns:
        标准化后的实体名称
    """
    # 移除前后空白
    entity = entity.strip()
    
    # 根据实体类型进行特定的标准化
    if entity_type == "时间":
        # 标准化日期格式
        entity = re.sub(r'(\d{4})年(\d{1,2})月(\d{1,2})日', r'\1-\2-\3', entity)
    elif entity_type == "补贴金额":
        # 标准化金额格式
        entity = re.sub(r'\s+', '', entity)
    
    return entity


def is_valid_entity(entity: str, min_length: int = 2, max_length: int = 50) -> bool:
    """
    判断是否为有效实体
    
    Args:
        entity: 实体名称
        min_length: 最小长度
        max_length: 最大长度
        
    Returns:
        是否有效
    """
    if not entity or not entity.strip():
        return False
    
    entity = entity.strip()
    
    # 长度检查
    if len(entity) < min_length or len(entity) > max_length:
        return False
    
    # 不能全是数字或标点
    if re.match(r'^[\d\s\W]+$', entity):
        return False
    
    return True


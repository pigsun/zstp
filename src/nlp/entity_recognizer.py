"""
实体识别器 - 识别农业政策文献中的实体
"""
import re
from typing import List, Dict, Tuple
import jieba
import jieba.posseg as pseg


class EntityRecognizer:
    """实体识别器类"""
    
    def __init__(self):
        """初始化实体识别器"""
        # 加载自定义词典
        self._load_custom_dict()
        
        # 定义实体识别规则
        self.entity_patterns = {
            "政策名称": [
                r'《[^》]{4,50}》',  # 书名号中的内容，至少4个字
                r'(?:关于|印发)?[^，。；！？\s]{4,30}(?:政策|办法|规定|条例|通知|意见|方案|计划|规划)',
            ],
            "发文机关": [
                r'(?:中华人民共和国)?(?:国务院|农业农村部|财政部|发改委|自然资源部|生态环境部|水利部|科技部|商务部)',
                r'(?:中共)?[^，。；！？\s]{2,15}(?:省|市|县|区)?(?:人民政府|党委|政府)',
                r'[^，。；！？\s]{2,12}(?:部|委|局|厅|署|办公室)',
            ],
            "时间": [
                r'\d{4}年\d{1,2}月\d{1,2}日',
                r'\d{4}年\d{1,2}月',
                r'\d{4}年',
                r'\d{4}-\d{1,2}-\d{1,2}',
            ],
            "地区": [
                r'(全国|华北|华东|华南|华中|西北|西南|东北|京津冀|长三角|珠三角)',
                r'[^\s]{2,10}(省|市|县|区|乡|镇|村)',
            ],
            "农作物": [
                r'(水稻|小麦|玉米|大豆|高粱|谷子|棉花|油菜|花生|芝麻|向日葵|甘蔗|甜菜|烟草|茶叶|蔬菜|水果|中药材)',
                r'(粮食|油料|糖料|棉麻|果蔬|经济作物)',
            ],
            "补贴金额": [
                r'\d+\.?\d*\s*[万亿千百]?元',
                r'\d+\.?\d*\s*[万亿千百]',
                r'[￥$]\s*\d+\.?\d*',
            ],
            "产业": [
                r'(种植业|养殖业|畜牧业|渔业|林业|农产品加工业|休闲农业|乡村旅游|农村电商)',
                r'[^\s]{2,10}(产业|行业)',
            ],
            "技术": [
                r'(智慧农业|精准农业|数字农业|生态农业|有机农业|绿色农业|设施农业)',
                r'[^\s]{2,15}技术',
            ],
            "组织机构": [
                r'(合作社|家庭农场|农业企业|龙头企业|专业大户)',
                r'[^\s]{2,20}(公司|企业|合作社|协会|联盟)',
            ],
            "法律法规": [
                r'《[^》]+(法|条例|规定|办法)》',
            ],
        }
        
        # 农业领域关键词
        self.agriculture_keywords = {
            '农业', '农村', '农民', '三农', '乡村', '粮食', '种植', '养殖',
            '畜牧', '渔业', '林业', '土地', '耕地', '农田', '灌溉', '化肥',
            '农药', '种子', '农机', '农产品', '农业现代化', '乡村振兴'
        }
    
    def _load_custom_dict(self):
        """加载自定义词典"""
        # 添加农业领域专业词汇
        custom_words = [
            # 政策相关
            '乡村振兴', '精准扶贫', '农业现代化', '农业供给侧改革',
            # 农作物
            '水稻', '小麦', '玉米', '大豆', '高粱', '棉花', '油菜',
            # 技术
            '智慧农业', '精准农业', '数字农业', '生态农业', '有机农业',
            # 组织
            '家庭农场', '农民合作社', '农业企业', '龙头企业',
            # 产业
            '种植业', '养殖业', '畜牧业', '渔业', '林业', '农产品加工业',
        ]
        
        for word in custom_words:
            jieba.add_word(word)
    
    def recognize(self, text: str) -> List[Dict[str, str]]:
        """
        识别文本中的实体
        
        Args:
            text: 输入文本
            
        Returns:
            实体列表，每个实体包含 {entity: 实体名, type: 实体类型, position: 位置}
        """
        entities = []
        
        # 基于规则的实体识别
        for entity_type, patterns in self.entity_patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text)
                for match in matches:
                    entity_text = match.group()
                    if self._is_valid_entity(entity_text, entity_type):
                        entities.append({
                            'entity': entity_text,
                            'type': entity_type,
                            'position': match.span(),
                            'method': 'rule'
                        })
        
        # 基于词性标注的实体识别
        entities.extend(self._recognize_by_pos(text))
        
        # 去重
        entities = self._deduplicate_entities(entities)
        
        return entities
    
    def _recognize_by_pos(self, text: str) -> List[Dict[str, str]]:
        """
        基于词性标注识别实体
        
        Args:
            text: 输入文本
            
        Returns:
            实体列表
        """
        entities = []
        words = pseg.cut(text)
        
        for word, flag in words:
            # 机构名（nt）
            if flag == 'nt' and len(word) > 2:
                entities.append({
                    'entity': word,
                    'type': '组织机构',
                    'position': (-1, -1),
                    'method': 'pos'
                })
            # 地名（ns）
            elif flag == 'ns' and len(word) > 1:
                entities.append({
                    'entity': word,
                    'type': '地区',
                    'position': (-1, -1),
                    'method': 'pos'
                })
            # 时间（t）
            elif flag == 't':
                entities.append({
                    'entity': word,
                    'type': '时间',
                    'position': (-1, -1),
                    'method': 'pos'
                })
        
        return entities
    
    def _is_valid_entity(self, entity: str, entity_type: str) -> bool:
        """
        判断实体是否有效
        
        Args:
            entity: 实体文本
            entity_type: 实体类型
            
        Returns:
            是否有效
        """
        # 长度检查
        if len(entity) < 2 or len(entity) > 100:
            return False
        
        # 不能全是数字或标点
        if re.match(r'^[\d\s\W]+$', entity) and entity_type not in ['时间', '补贴金额']:
            return False
        
        # 不能包含太多标点符号
        punctuation_count = sum(1 for c in entity if c in '，。；！？、：""''（）【】')
        if punctuation_count > len(entity) * 0.3:
            return False
        
        # 发文机关和政策名称不能以标点开头或结尾
        if entity_type in ['发文机关', '政策名称']:
            if entity[0] in '，。；！？、：""''（）【】' or entity[-1] in '，。；！？、：""''（）【】':
                return False
            
            # 不能包含明显的句子片段标志
            invalid_starts = ['为', '的', '了', '和', '与', '及', '或', '等', '、']
            invalid_ends = ['为', '的', '了', '和', '与', '及', '或']
            if entity[0] in invalid_starts or entity[-1] in invalid_ends:
                return False
        
        # 发文机关必须包含机构关键词
        if entity_type == '发文机关':
            org_keywords = ['部', '委', '局', '厅', '署', '办', '政府', '院', '会', '中心']
            if not any(keyword in entity for keyword in org_keywords):
                return False
        
        # 政策名称必须包含政策关键词或书名号
        if entity_type == '政策名称':
            policy_keywords = ['政策', '办法', '规定', '条例', '通知', '意见', '方案', '计划', '规划', '《', '》']
            if not any(keyword in entity for keyword in policy_keywords):
                return False
        
        return True
    
    def _deduplicate_entities(self, entities: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        实体去重
        
        Args:
            entities: 实体列表
            
        Returns:
            去重后的实体列表
        """
        seen = set()
        unique_entities = []
        
        for entity in entities:
            key = (entity['entity'], entity['type'])
            if key not in seen:
                seen.add(key)
                unique_entities.append(entity)
        
        return unique_entities
    
    def extract_entities_by_type(self, text: str, entity_type: str) -> List[str]:
        """
        提取指定类型的实体
        
        Args:
            text: 输入文本
            entity_type: 实体类型
            
        Returns:
            实体列表
        """
        all_entities = self.recognize(text)
        return [e['entity'] for e in all_entities if e['type'] == entity_type]
    
    def get_entity_statistics(self, entities: List[Dict[str, str]]) -> Dict[str, int]:
        """
        统计各类型实体数量
        
        Args:
            entities: 实体列表
            
        Returns:
            统计结果字典
        """
        stats = {}
        for entity in entities:
            entity_type = entity['type']
            stats[entity_type] = stats.get(entity_type, 0) + 1
        return stats


if __name__ == "__main__":
    # 测试代码
    recognizer = EntityRecognizer()
    
    test_text = """
    农业农村部关于印发《全国乡村产业发展规划（2020-2025年）》的通知
    各省、自治区、直辖市农业农村（农牧）厅（局、委），新疆生产建设兵团农业农村局：
    为贯彻落实党中央、国务院决策部署，推动乡村产业高质量发展，
    现将《全国乡村产业发展规划（2020-2025年）》印发给你们，请认真贯彻执行。
    对水稻、小麦、玉米等主要粮食作物，给予每亩100元的补贴。
    """
    
    entities = recognizer.recognize(test_text)
    
    print("识别到的实体：")
    for entity in entities:
        print(f"  {entity['type']}: {entity['entity']}")
    
    print("\n实体统计：")
    stats = recognizer.get_entity_statistics(entities)
    for entity_type, count in stats.items():
        print(f"  {entity_type}: {count}")


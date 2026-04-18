"""
关系抽取器 - 从文本中抽取实体间的关系
"""
import re
from typing import List, Dict, Tuple


class RelationExtractor:
    """关系抽取器类"""
    
    def __init__(self):
        """初始化关系抽取器"""
        # 定义关系抽取模式
        self.relation_patterns = [
            # 发布关系：机关 + 发布/印发/制定 + 政策
            {
                'relation': '发布',
                'pattern': r'([^，。；！？\s]{2,20}(?:部|委|局|厅|办|政府))(?:发布|印发|制定|出台|颁布)(?:了)?(?:《)?([^，。；！？]{4,40}(?:政策|办法|规定|条例|通知|意见|方案|计划|规划)|《[^》]{4,40}》)',
                'head_group': 1,
                'tail_group': 2,
                'head_type': '发文机关',
                'tail_type': '政策名称'
            },
            # 适用于关系：政策 + 适用于/面向 + 地区
            {
                'relation': '适用于',
                'pattern': r'(.{2,30}(?:政策|办法|规定|条例)|《[^》]+》)(?:适用于|面向|针对)(.{2,15}(?:省|市|县|区|地区|全国))',
                'head_group': 1,
                'tail_group': 2,
                'head_type': '政策名称',
                'tail_type': '地区'
            },
            # 涉及关系：政策 + 涉及/关于 + 产业/农作物
            {
                'relation': '涉及',
                'pattern': r'(.{2,30}(?:政策|办法|规定|条例)|《[^》]+》)(?:涉及|关于|支持)(.{2,15}(?:产业|种植|养殖|农作物|水稻|小麦|玉米|大豆))',
                'head_group': 1,
                'tail_group': 2,
                'head_type': '政策名称',
                'tail_type': '产业'
            },
            # 规定关系：政策 + 规定/给予 + 补贴金额
            {
                'relation': '规定',
                'pattern': r'(.{2,30}(?:政策|办法|规定|条例)|《[^》]+》)(?:规定|给予|补贴|发放)(?:.*?)(\d+\.?\d*\s*[万亿千百]?元)',
                'head_group': 1,
                'tail_group': 2,
                'head_type': '政策名称',
                'tail_type': '补贴金额'
            },
            # 实施时间关系：政策 + 于/自 + 时间 + 实施/施行
            {
                'relation': '实施时间',
                'pattern': r'(.{2,30}(?:政策|办法|规定|条例)|《[^》]+》)(?:于|自)(\d{4}年\d{1,2}月\d{1,2}日|\d{4}年\d{1,2}月|\d{4}年)(?:起)?(?:实施|施行|执行)',
                'head_group': 1,
                'tail_group': 2,
                'head_type': '政策名称',
                'tail_type': '时间'
            },
            # 管理关系：机构 + 管理/负责 + 产业
            {
                'relation': '管理',
                'pattern': r'(.{2,15}(?:部|委|局|厅|办|政府))(?:管理|负责|主管)(.{2,15}(?:产业|行业))',
                'head_group': 1,
                'tail_group': 2,
                'head_type': '组织机构',
                'tail_type': '产业'
            },
            # 应用关系：技术 + 应用于/用于 + 产业/农作物
            {
                'relation': '应用',
                'pattern': r'(.{2,15}技术)(?:应用于|用于|服务于)(.{2,15}(?:产业|种植|养殖|水稻|小麦|玉米))',
                'head_group': 1,
                'tail_group': 2,
                'head_type': '技术',
                'tail_type': '产业'
            },
            # 引用关系：政策 + 依据/根据 + 法律法规
            {
                'relation': '引用',
                'pattern': r'(.{2,30}(?:政策|办法|规定|条例)|《[^》]+》)(?:依据|根据|按照)(《[^》]+(?:法|条例|规定|办法)》)',
                'head_group': 1,
                'tail_group': 2,
                'head_type': '政策名称',
                'tail_type': '法律法规'
            },
        ]
        
        # 简单的关系触发词
        self.relation_triggers = {
            '发布': ['发布', '印发', '制定', '出台', '颁布'],
            '适用于': ['适用于', '面向', '针对'],
            '涉及': ['涉及', '关于', '支持'],
            '规定': ['规定', '给予', '补贴', '发放'],
            '实施时间': ['实施', '施行', '执行'],
            '管理': ['管理', '负责', '主管'],
            '应用': ['应用于', '用于', '服务于'],
            '引用': ['依据', '根据', '按照'],
        }
    
    def extract(self, text: str, entities: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        从文本中抽取关系
        
        Args:
            text: 输入文本
            entities: 已识别的实体列表
            
        Returns:
            关系三元组列表，每个关系包含 {head: 头实体, relation: 关系, tail: 尾实体}
        """
        relations = []
        
        # 基于模式的关系抽取
        relations.extend(self._extract_by_pattern(text))
        
        # 基于实体对的关系抽取
        relations.extend(self._extract_by_entity_pairs(text, entities))
        
        # 去重
        relations = self._deduplicate_relations(relations)
        
        return relations
    
    def _extract_by_pattern(self, text: str) -> List[Dict[str, str]]:
        """
        基于预定义模式抽取关系
        
        Args:
            text: 输入文本
            
        Returns:
            关系列表
        """
        relations = []
        
        for pattern_dict in self.relation_patterns:
            pattern = pattern_dict['pattern']
            relation_type = pattern_dict['relation']
            
            matches = re.finditer(pattern, text)
            for match in matches:
                try:
                    head = match.group(pattern_dict['head_group']).strip()
                    tail = match.group(pattern_dict['tail_group']).strip()
                    
                    # 清理实体文本
                    head = self._clean_entity(head)
                    tail = self._clean_entity(tail)
                    
                    if head and tail and head != tail and self._is_valid_relation(head, tail):
                        relations.append({
                            'head': head,
                            'head_type': pattern_dict['head_type'],
                            'relation': relation_type,
                            'tail': tail,
                            'tail_type': pattern_dict['tail_type'],
                            'method': 'pattern'
                        })
                except:
                    continue
        
        return relations
    
    def _clean_entity(self, entity: str) -> str:
        """
        清理实体文本，去除前后的标点和无效字符
        
        Args:
            entity: 原始实体文本
            
        Returns:
            清理后的实体文本
        """
        # 去除前后空格
        entity = entity.strip()
        
        # 去除前后的标点符号
        while entity and entity[0] in '，。；！？、：""''（）【】《》':
            entity = entity[1:]
        while entity and entity[-1] in '，。；！？、：""''（）【】':
            entity = entity[:-1]
        
        # 去除前后的连接词
        invalid_prefixes = ['的', '了', '和', '与', '及', '或', '等']
        for prefix in invalid_prefixes:
            if entity.startswith(prefix):
                entity = entity[len(prefix):]
        
        invalid_suffixes = ['的', '了', '和', '与', '及', '或']
        for suffix in invalid_suffixes:
            if entity.endswith(suffix):
                entity = entity[:-len(suffix)]
        
        return entity.strip()
    
    def _is_valid_relation(self, head: str, tail: str) -> bool:
        """
        判断关系是否有效
        
        Args:
            head: 头实体
            tail: 尾实体
            
        Returns:
            是否有效
        """
        # 长度检查
        if len(head) < 2 or len(tail) < 2:
            return False
        
        if len(head) > 50 or len(tail) > 100:
            return False
        
        # 不能包含太多标点
        for entity in [head, tail]:
            punct_count = sum(1 for c in entity if c in '，。；！？、：')
            if punct_count > 3:
                return False
        
        return True
    
    def _extract_by_entity_pairs(self, text: str, entities: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        基于实体对抽取关系
        
        Args:
            text: 输入文本
            entities: 实体列表
            
        Returns:
            关系列表
        """
        relations = []
        
        # 遍历实体对
        for i, entity1 in enumerate(entities):
            for entity2 in entities[i+1:]:
                # 检查两个实体在文本中的距离
                pos1 = text.find(entity1['entity'])
                pos2 = text.find(entity2['entity'])
                
                if pos1 == -1 or pos2 == -1:
                    continue
                
                # 确保实体顺序
                if pos1 > pos2:
                    entity1, entity2 = entity2, entity1
                    pos1, pos2 = pos2, pos1
                
                # 提取两个实体之间的文本
                between_text = text[pos1:pos2 + len(entity2['entity'])]
                
                # 如果距离太远，跳过
                if len(between_text) > 200:
                    continue
                
                # 检查是否包含关系触发词
                relation_type = self._find_relation_type(between_text, entity1['type'], entity2['type'])
                
                if relation_type:
                    relations.append({
                        'head': entity1['entity'],
                        'head_type': entity1['type'],
                        'relation': relation_type,
                        'tail': entity2['entity'],
                        'tail_type': entity2['type'],
                        'method': 'entity_pair'
                    })
        
        return relations
    
    def _find_relation_type(self, text: str, head_type: str, tail_type: str) -> str:
        """
        根据文本和实体类型判断关系类型
        
        Args:
            text: 文本片段
            head_type: 头实体类型
            tail_type: 尾实体类型
            
        Returns:
            关系类型，如果没有找到返回None
        """
        # 定义实体类型对应的关系
        type_pair_relations = {
            ('发文机关', '政策名称'): '发布',
            ('政策名称', '地区'): '适用于',
            ('政策名称', '产业'): '涉及',
            ('政策名称', '农作物'): '涉及',
            ('政策名称', '补贴金额'): '规定',
            ('政策名称', '时间'): '实施时间',
            ('组织机构', '产业'): '管理',
            ('技术', '产业'): '应用',
            ('技术', '农作物'): '应用',
            ('政策名称', '法律法规'): '引用',
        }
        
        # 检查实体类型对
        relation = type_pair_relations.get((head_type, tail_type))
        
        if relation:
            # 检查是否包含相应的触发词
            triggers = self.relation_triggers.get(relation, [])
            for trigger in triggers:
                if trigger in text:
                    return relation
        
        return None
    
    def _deduplicate_relations(self, relations: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        关系去重
        
        Args:
            relations: 关系列表
            
        Returns:
            去重后的关系列表
        """
        seen = set()
        unique_relations = []
        
        for relation in relations:
            key = (relation['head'], relation['relation'], relation['tail'])
            if key not in seen:
                seen.add(key)
                unique_relations.append(relation)
        
        return unique_relations
    
    def get_relation_statistics(self, relations: List[Dict[str, str]]) -> Dict[str, int]:
        """
        统计各类型关系数量
        
        Args:
            relations: 关系列表
            
        Returns:
            统计结果字典
        """
        stats = {}
        for relation in relations:
            relation_type = relation['relation']
            stats[relation_type] = stats.get(relation_type, 0) + 1
        return stats


if __name__ == "__main__":
    # 测试代码
    from entity_recognizer import EntityRecognizer
    
    extractor = RelationExtractor()
    recognizer = EntityRecognizer()
    
    test_text = """
    农业农村部发布了《全国乡村产业发展规划（2020-2025年）》。
    该政策适用于全国各省市，涉及种植业、养殖业等多个产业。
    政策规定对水稻、小麦、玉米等主要粮食作物给予每亩100元的补贴。
    该规划自2020年1月1日起实施。
    """
    
    # 先识别实体
    entities = recognizer.recognize(test_text)
    print("识别到的实体：")
    for entity in entities:
        print(f"  {entity['type']}: {entity['entity']}")
    
    # 抽取关系
    relations = extractor.extract(test_text, entities)
    print("\n抽取到的关系：")
    for relation in relations:
        print(f"  ({relation['head']}) --[{relation['relation']}]--> ({relation['tail']})")
    
    print("\n关系统计：")
    stats = extractor.get_relation_statistics(relations)
    for relation_type, count in stats.items():
        print(f"  {relation_type}: {count}")


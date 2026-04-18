"""
智能问答系统
"""
import re
import logging
from typing import List, Dict, Optional
import jieba
import jieba.posseg as pseg

from ..kg.neo4j_connector import Neo4jConnector


class QASystem:
    """智能问答系统类"""
    
    def __init__(self, neo4j_uri: str, neo4j_user: str, neo4j_password: str):
        """
        初始化问答系统
        
        Args:
            neo4j_uri: Neo4j数据库URI
            neo4j_user: 用户名
            neo4j_password: 密码
        """
        self.neo4j = Neo4jConnector(neo4j_uri, neo4j_user, neo4j_password)
        
        # 问题模板（按优先级排序，越靠前优先级越高）
        self.question_patterns = [
            # 机构发布政策查询（优先级最高）
            {
                'pattern': r'(.{2,15}(?:部|局|委|厅|署|院|会|中心|办公室))(发布|制定|出台|颁布)(了)?(哪些|什么)(.{0,10})(政策|法规|通知|文件)',
                'type': 'org_policy_query'
            },
            # 查询某类实体
            {
                'pattern': r'(有哪些|列出|查询)(.{0,10})(政策|补贴|法规|技术|产业|农作物)',
                'type': 'list_entities',
                'entity_type_map': {
                    '政策': '政策名称',
                    '补贴': '补贴金额',
                    '法规': '法律法规',
                    '技术': '技术',
                    '产业': '产业',
                    '农作物': '农作物'
                }
            },
            # 时间相关查询
            {
                'pattern': r'(\d{4}年?)(.{0,10})(政策|法规|通知)',
                'type': 'time_query'
            },
            # 地区相关查询
            {
                'pattern': r'(.{2,10}(?:省|市|县|区))(.{0,10})(政策|补贴)',
                'type': 'region_query'
            },
            # 查询实体属性
            {
                'pattern': r'(.+)(是什么|内容|介绍|详情)',
                'type': 'entity_info'
            },
            # 查询实体关系（优先级最低，避免误匹配）
            {
                'pattern': r'^(.{2,10})(发布|制定|涉及|适用于|管理)(.{2,10})$',
                'type': 'entity_relation'
            },
        ]
        
        # 关系类型映射
        self.relation_map = {
            '发布': '发布',
            '制定': '发布',
            '出台': '发布',
            '颁布': '发布',
            '涉及': '涉及',
            '关于': '涉及',
            '适用于': '适用于',
            '面向': '适用于',
            '管理': '管理',
            '负责': '管理',
        }
        
        logging.info("智能问答系统初始化完成")
    
    def answer(self, question: str) -> Dict:
        """
        回答问题
        
        Args:
            question: 用户问题
            
        Returns:
            答案字典，包含answer和data字段
        """
        logging.info(f"收到问题: {question}")
        
        # 分析问题类型
        question_type, params = self._analyze_question(question)
        
        logging.info(f"问题类型: {question_type}, 参数: {params}")
        
        # 根据问题类型生成答案
        if question_type == 'org_policy_query':
            return self._answer_org_policy_query(params)
        elif question_type == 'list_entities':
            return self._answer_list_entities(params)
        elif question_type == 'entity_relation':
            return self._answer_entity_relation(params)
        elif question_type == 'entity_info':
            return self._answer_entity_info(params)
        elif question_type == 'time_query':
            return self._answer_time_query(params)
        elif question_type == 'region_query':
            return self._answer_region_query(params)
        else:
            return self._answer_general(question)
    
    def _analyze_question(self, question: str) -> tuple:
        """
        分析问题类型和参数
        
        Args:
            question: 用户问题
            
        Returns:
            (问题类型, 参数字典)
        """
        # 尝试匹配问题模板
        for pattern_dict in self.question_patterns:
            match = re.search(pattern_dict['pattern'], question)
            if match:
                question_type = pattern_dict['type']
                
                if question_type == 'org_policy_query':
                    org_name = match.group(1).strip()
                    return question_type, {'org_name': org_name}
                
                elif question_type == 'list_entities':
                    entity_keyword = match.group(3)
                    entity_type = pattern_dict['entity_type_map'].get(entity_keyword, entity_keyword)
                    return question_type, {'entity_type': entity_type}
                
                elif question_type == 'entity_relation':
                    entity1 = match.group(1).strip()
                    relation = match.group(2).strip()
                    entity2 = match.group(3).strip()
                    return question_type, {
                        'entity1': entity1,
                        'relation': self.relation_map.get(relation, relation),
                        'entity2': entity2
                    }
                
                elif question_type == 'entity_info':
                    entity = match.group(1).strip()
                    return question_type, {'entity': entity}
                
                elif question_type == 'time_query':
                    time = match.group(1).strip()
                    entity_type = match.group(3).strip()
                    return question_type, {'time': time, 'entity_type': entity_type}
                
                elif question_type == 'region_query':
                    region = match.group(1).strip()
                    entity_type = match.group(3).strip()
                    return question_type, {'region': region, 'entity_type': entity_type}
        
        # 提取关键词
        keywords = self._extract_keywords(question)
        return 'general', {'keywords': keywords}
    
    def _extract_keywords(self, text: str) -> List[str]:
        """
        提取关键词
        
        Args:
            text: 文本
            
        Returns:
            关键词列表
        """
        words = pseg.cut(text)
        keywords = []
        
        for word, flag in words:
            # 保留名词、动词、形容词
            if flag.startswith('n') or flag.startswith('v') or flag.startswith('a'):
                if len(word) > 1:
                    keywords.append(word)
        
        return keywords
    
    def _answer_org_policy_query(self, params: Dict) -> Dict:
        """
        回答机构发布政策的问题
        
        Args:
            params: 参数字典，包含 org_name
            
        Returns:
            答案字典
        """
        org_name = params['org_name']
        
        # 方法1: 查询发文机关节点
        query = """
        MATCH (org:发文机关)-[r:发布]->(policy:政策名称)
        WHERE org.name CONTAINS $org_name
        RETURN policy
        LIMIT 50
        """
        results = self.neo4j.execute_query(query, {'org_name': org_name})
        
        # 方法2: 如果没有结果，尝试在政策名称中搜索机构名
        if not results:
            query = """
            MATCH (policy:政策名称)
            WHERE policy.name CONTAINS $org_name
            RETURN policy
            LIMIT 50
            """
            results = self.neo4j.execute_query(query, {'org_name': org_name})
        
        # 方法3: 如果还是没有结果，尝试搜索所有节点
        if not results:
            query = """
            MATCH (n)
            WHERE n.name CONTAINS $org_name AND (n:政策名称 OR n:发文机关)
            RETURN n as policy
            LIMIT 50
            """
            results = self.neo4j.execute_query(query, {'org_name': org_name})
        
        if not results:
            return {
                'answer': f"抱歉，没有找到 {org_name} 发布的政策信息。\n\n可能的原因：\n1. 数据库中暂无该机构的政策数据\n2. 机构名称可能不完全匹配\n\n建议：\n- 尝试使用关键词搜索，如农业政策、补贴政策等\n- 查看数据库中有哪些政策：输入有哪些政策",
                'data': [],
                'count': 0
            }
        
        # 生成答案
        policies = []
        for result in results:
            policy = result.get('policy', result.get('n', {}))
            if policy and 'name' in policy:
                policies.append(policy)
        
        # 去重
        seen = set()
        unique_policies = []
        for policy in policies:
            name = policy['name']
            if name not in seen:
                seen.add(name)
                unique_policies.append(policy)
        
        answer = f"找到 {len(unique_policies)} 个 {org_name} 相关的政策：\n\n"
        for i, policy in enumerate(unique_policies[:20]):
            answer += f"{i+1}. {policy['name']}\n"
        
        if len(unique_policies) > 20:
            answer += f"\n... 还有 {len(unique_policies) - 20} 个政策"
        
        return {
            'answer': answer,
            'data': unique_policies,
            'count': len(unique_policies)
        }
    
    def _answer_list_entities(self, params: Dict) -> Dict:
        """
        回答列举实体类型的问题
        
        Args:
            params: 参数字典
            
        Returns:
            答案字典
        """
        entity_type = params['entity_type']
        
        # 查询该类型的所有实体
        nodes = self.neo4j.find_nodes_by_label(entity_type, limit=50)
        
        if not nodes:
            return {
                'answer': f"抱歉，没有找到相关的{entity_type}信息。",
                'data': []
            }
        
        # 生成答案
        entity_names = [node['name'] for node in nodes]
        answer = f"找到 {len(entity_names)} 个{entity_type}：\n"
        answer += "\n".join([f"{i+1}. {name}" for i, name in enumerate(entity_names[:20])])
        
        if len(entity_names) > 20:
            answer += f"\n... 还有 {len(entity_names) - 20} 个"
        
        return {
            'answer': answer,
            'data': nodes,
            'count': len(nodes)
        }
    
    def _answer_entity_relation(self, params: Dict) -> Dict:
        """
        回答实体关系问题
        
        Args:
            params: 参数字典
            
        Returns:
            答案字典
        """
        entity1 = params['entity1']
        relation = params['relation']
        entity2 = params.get('entity2', '')
        
        # 构建查询
        if entity2:
            query = f"""
            MATCH (a)-[r:{relation}]->(b)
            WHERE a.name CONTAINS $entity1 AND b.name CONTAINS $entity2
            RETURN a, r, b
            LIMIT 20
            """
            results = self.neo4j.execute_query(query, {'entity1': entity1, 'entity2': entity2})
        else:
            query = f"""
            MATCH (a)-[r:{relation}]->(b)
            WHERE a.name CONTAINS $entity1
            RETURN a, r, b
            LIMIT 20
            """
            results = self.neo4j.execute_query(query, {'entity1': entity1})
        
        if not results:
            return {
                'answer': f"抱歉，没有找到关于 {entity1} 和 {entity2} 之间 {relation} 关系的信息。",
                'data': []
            }
        
        # 生成答案
        answer = f"找到 {len(results)} 条相关信息：\n"
        for i, result in enumerate(results[:10]):
            a_name = result['a']['name']
            b_name = result['b']['name']
            answer += f"{i+1}. {a_name} {relation} {b_name}\n"
        
        if len(results) > 10:
            answer += f"... 还有 {len(results) - 10} 条"
        
        return {
            'answer': answer,
            'data': results,
            'count': len(results)
        }
    
    def _answer_entity_info(self, params: Dict) -> Dict:
        """
        回答实体信息问题
        
        Args:
            params: 参数字典
            
        Returns:
            答案字典
        """
        entity = params['entity']
        
        # 查询实体节点
        query = """
        MATCH (n)
        WHERE n.name CONTAINS $entity
        RETURN n
        LIMIT 5
        """
        results = self.neo4j.execute_query(query, {'entity': entity})
        
        if not results:
            return {
                'answer': f"抱歉，没有找到关于 {entity} 的信息。",
                'data': []
            }
        
        # 查询实体的关系
        node = results[0]['n']
        entity_name = node['name']
        
        query = """
        MATCH (a {name: $name})-[r]->(b)
        RETURN type(r) as relation, b.name as target
        LIMIT 20
        """
        relations = self.neo4j.execute_query(query, {'name': entity_name})
        
        # 生成答案
        answer = f"关于 {entity_name} 的信息：\n\n"
        
        # 添加属性信息
        answer += "基本信息：\n"
        for key, value in node.items():
            if key != 'name':
                answer += f"  {key}: {value}\n"
        
        # 添加关系信息
        if relations:
            answer += f"\n相关关系（共{len(relations)}条）：\n"
            for i, rel in enumerate(relations[:10]):
                answer += f"{i+1}. {rel['relation']} {rel['target']}\n"
            
            if len(relations) > 10:
                answer += f"... 还有 {len(relations) - 10} 条"
        
        return {
            'answer': answer,
            'data': {
                'node': node,
                'relations': relations
            }
        }
    
    def _answer_time_query(self, params: Dict) -> Dict:
        """
        回答时间相关问题
        
        Args:
            params: 参数字典
            
        Returns:
            答案字典
        """
        time = params['time']
        entity_type = params.get('entity_type', '政策名称')
        
        # 查询包含该时间的实体
        query = f"""
        MATCH (n:{entity_type})
        WHERE n.name CONTAINS $time
        RETURN n
        LIMIT 20
        """
        results = self.neo4j.execute_query(query, {'time': time})
        
        if not results:
            # 尝试通过关系查询
            query = """
            MATCH (n)-[r:实施时间]->(t:时间)
            WHERE t.name CONTAINS $time
            RETURN n
            LIMIT 20
            """
            results = self.neo4j.execute_query(query, {'time': time})
        
        if not results:
            return {
                'answer': f"抱歉，没有找到 {time} 相关的{entity_type}信息。",
                'data': []
            }
        
        # 生成答案
        answer = f"找到 {len(results)} 个 {time} 相关的{entity_type}：\n"
        for i, result in enumerate(results):
            name = result['n']['name']
            answer += f"{i+1}. {name}\n"
        
        return {
            'answer': answer,
            'data': results,
            'count': len(results)
        }
    
    def _answer_region_query(self, params: Dict) -> Dict:
        """
        回答地区相关问题
        
        Args:
            params: 参数字典
            
        Returns:
            答案字典
        """
        region = params['region']
        entity_type = params.get('entity_type', '政策名称')
        
        # 查询适用于该地区的政策
        query = f"""
        MATCH (p:{entity_type})-[r:适用于]->(g:地区)
        WHERE g.name CONTAINS $region
        RETURN p
        LIMIT 20
        """
        results = self.neo4j.execute_query(query, {'region': region})
        
        if not results:
            # 尝试名称包含地区的查询
            query = f"""
            MATCH (n:{entity_type})
            WHERE n.name CONTAINS $region
            RETURN n
            LIMIT 20
            """
            results = self.neo4j.execute_query(query, {'region': region})
        
        if not results:
            return {
                'answer': f"抱歉，没有找到 {region} 相关的{entity_type}信息。",
                'data': []
            }
        
        # 生成答案
        answer = f"找到 {len(results)} 个 {region} 相关的{entity_type}：\n"
        for i, result in enumerate(results):
            name = result.get('p', result.get('n'))['name']
            answer += f"{i+1}. {name}\n"
        
        return {
            'answer': answer,
            'data': results,
            'count': len(results)
        }
    
    def _answer_general(self, question: str) -> Dict:
        """
        回答一般性问题（关键词搜索）
        
        Args:
            question: 问题
            
        Returns:
            答案字典
        """
        # 提取关键词
        keywords = self._extract_keywords(question)
        
        if not keywords:
            return {
                'answer': "抱歉，我没有理解您的问题。请尝试更具体的提问。",
                'data': []
            }
        
        # 使用关键词搜索
        results = []
        for keyword in keywords[:3]:  # 只使用前3个关键词
            query = """
            MATCH (n)
            WHERE n.name CONTAINS $keyword
            RETURN n
            LIMIT 10
            """
            keyword_results = self.neo4j.execute_query(query, {'keyword': keyword})
            results.extend(keyword_results)
        
        if not results:
            return {
                'answer': f"抱歉，没有找到与 {', '.join(keywords)} 相关的信息。",
                'data': []
            }
        
        # 去重
        seen = set()
        unique_results = []
        for result in results:
            name = result['n']['name']
            if name not in seen:
                seen.add(name)
                unique_results.append(result)
        
        # 生成答案
        answer = f"找到 {len(unique_results)} 条相关信息：\n"
        for i, result in enumerate(unique_results[:10]):
            name = result['n']['name']
            answer += f"{i+1}. {name}\n"
        
        if len(unique_results) > 10:
            answer += f"... 还有 {len(unique_results) - 10} 条"
        
        return {
            'answer': answer,
            'data': unique_results,
            'count': len(unique_results)
        }
    
    def close(self):
        """关闭连接"""
        self.neo4j.close()
        logging.info("智能问答系统已关闭")


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # 创建问答系统
    qa = QASystem(
        neo4j_uri="bolt://localhost:7687",
        neo4j_user="neo4j",
        neo4j_password="password"
    )
    
    # 测试问题
    test_questions = [
        "有哪些农业政策？",
        "农业农村部发布了哪些政策？",
        "2020年的农业政策有哪些？",
        "水稻种植相关的政策有哪些？",
    ]
    
    for question in test_questions:
        print(f"\n问题: {question}")
        result = qa.answer(question)
        print(f"答案: {result['answer']}")
    
    qa.close()


"""
知识图谱构建器
"""
import logging
from typing import List, Dict
from tqdm import tqdm

from ..parser.document_parser import DocumentParser
from ..nlp.entity_recognizer import EntityRecognizer
from ..nlp.relation_extractor import RelationExtractor
from .neo4j_connector import Neo4jConnector


class GraphBuilder:
    """知识图谱构建器类"""
    
    def __init__(self, neo4j_uri: str, neo4j_user: str, neo4j_password: str):
        """
        初始化图谱构建器
        
        Args:
            neo4j_uri: Neo4j数据库URI
            neo4j_user: 用户名
            neo4j_password: 密码
        """
        self.parser = DocumentParser()
        self.entity_recognizer = EntityRecognizer()
        self.relation_extractor = RelationExtractor()
        self.neo4j = Neo4jConnector(neo4j_uri, neo4j_user, neo4j_password)
        
        logging.info("知识图谱构建器初始化完成")
    
    def build_from_directory(self, directory: str, clear_existing: bool = False):
        """
        从目录中的文档构建知识图谱
        
        Args:
            directory: 文档目录路径
            clear_existing: 是否清空现有图谱
        """
        logging.info(f"开始从目录构建知识图谱: {directory}")
        
        # 清空现有图谱（如果需要）
        if clear_existing:
            logging.warning("清空现有图谱数据...")
            self.neo4j.clear_database()
        
        # 创建索引
        logging.info("创建数据库索引...")
        self.neo4j.create_indexes()
        
        # 解析文档
        logging.info("解析文档...")
        documents = self.parser.batch_parse(directory)
        
        if not documents:
            logging.warning("没有成功解析的文档")
            return
        
        logging.info(f"成功解析 {len(documents)} 个文档")
        
        # 处理每个文档
        total_entities = 0
        total_relations = 0
        success_count = 0
        fail_count = 0
        
        for i, doc in enumerate(documents, 1):
            try:
                logging.info(f"\n处理文档 {i}/{len(documents)}: {doc['filename']}")
                entities, relations = self._process_document(doc)
                total_entities += len(entities)
                total_relations += len(relations)
                success_count += 1
                logging.info(f"  ✓ 成功")
            except KeyboardInterrupt:
                logging.warning("\n用户中断，正在保存已处理的数据...")
                break
            except Exception as e:
                logging.error(f"  ✗ 处理文档失败: {str(e)}")
                fail_count += 1
                continue
        
        # 输出统计信息
        stats = self.neo4j.get_statistics()
        logging.info(f"\n知识图谱构建完成！")
        logging.info(f"  总文档数: {len(documents)}")
        logging.info(f"  成功处理: {success_count}")
        logging.info(f"  失败数量: {fail_count}")
        logging.info(f"  提取实体: {total_entities}")
        logging.info(f"  提取关系: {total_relations}")
        logging.info(f"  图谱节点: {stats['total_nodes']}")
        logging.info(f"  图谱关系: {stats['total_relationships']}")
        
        # 输出各类型统计
        logging.info(f"\n节点类型分布:")
        for label, count in stats['node_labels'].items():
            logging.info(f"  {label}: {count}")
        
        logging.info(f"\n关系类型分布:")
        for rel_type, count in stats['relationship_types'].items():
            logging.info(f"  {rel_type}: {count}")
    
    def _process_document(self, document: Dict) -> tuple:
        """
        处理单个文档
        
        Args:
            document: 文档信息
            
        Returns:
            (实体列表, 关系列表)
        """
        text = document['content']
        filename = document['filename']
        
        # 限制文本长度，避免处理过长文本导致卡顿
        max_length = 50000  # 最多处理5万字符
        if len(text) > max_length:
            logging.warning(f"文档 {filename} 内容过长({len(text)}字符)，截取前{max_length}字符")
            text = text[:max_length]
        
        # 实体识别
        try:
            entities = self.entity_recognizer.recognize(text)
            logging.info(f"  识别到 {len(entities)} 个实体")
        except Exception as e:
            logging.error(f"  实体识别失败: {str(e)}")
            entities = []
        
        # 关系抽取
        try:
            relations = self.relation_extractor.extract(text, entities)
            logging.info(f"  抽取到 {len(relations)} 个关系")
        except Exception as e:
            logging.error(f"  关系抽取失败: {str(e)}")
            relations = []
        
        # 创建文档节点
        doc_properties = {
            'name': filename,
            'filepath': document['filepath'],
            'format': document['format'],
            'content_length': len(text)
        }
        
        # 添加元数据
        if document.get('metadata'):
            metadata = document['metadata']
            if metadata.get('title'):
                doc_properties['title'] = metadata['title']
            if metadata.get('author'):
                doc_properties['author'] = metadata['author']
        
        self.neo4j.create_or_merge_node('文档', doc_properties, unique_key='name')
        
        # 创建实体节点
        for entity in entities:
            entity_label = entity['type']
            entity_name = entity['entity']
            
            entity_properties = {
                'name': entity_name,
                'type': entity_label
            }
            
            self.neo4j.create_or_merge_node(entity_label, entity_properties, unique_key='name')
            
            # 创建文档到实体的关系
            try:
                self.neo4j.create_relationship(
                    '文档', filename,
                    entity_label, entity_name,
                    '包含'
                )
            except Exception as e:
                logging.debug(f"创建文档-实体关系失败: {str(e)}")
        
        # 创建实体间的关系
        for relation in relations:
            head = relation['head']
            head_type = relation['head_type']
            tail = relation['tail']
            tail_type = relation['tail_type']
            relation_type = relation['relation']
            
            # 确保头尾实体节点存在
            self.neo4j.create_or_merge_node(head_type, {'name': head, 'type': head_type}, unique_key='name')
            self.neo4j.create_or_merge_node(tail_type, {'name': tail, 'type': tail_type}, unique_key='name')
            
            # 创建关系
            try:
                self.neo4j.create_relationship(
                    head_type, head,
                    tail_type, tail,
                    relation_type
                )
            except Exception as e:
                logging.debug(f"创建关系失败: {str(e)}")
        
        return entities, relations
    
    def add_document(self, file_path: str):
        """
        添加单个文档到知识图谱
        
        Args:
            file_path: 文档路径
        """
        logging.info(f"添加文档到知识图谱: {file_path}")
        
        # 解析文档
        document = self.parser.parse(file_path)
        
        if not document or not document['content']:
            logging.error(f"文档解析失败或内容为空: {file_path}")
            return
        
        # 处理文档
        entities, relations = self._process_document(document)
        
        logging.info(f"文档处理完成: 提取 {len(entities)} 个实体, {len(relations)} 个关系")
    
    def query_entity(self, entity_name: str, entity_type: str = None) -> Dict:
        """
        查询实体信息
        
        Args:
            entity_name: 实体名称
            entity_type: 实体类型（可选）
            
        Returns:
            实体信息
        """
        if entity_type:
            return self.neo4j.find_node(entity_type, {'name': entity_name})
        else:
            # 尝试所有类型
            for label in ['政策名称', '发文机关', '地区', '农作物', '产业', '组织机构', '技术', '法律法规']:
                node = self.neo4j.find_node(label, {'name': entity_name})
                if node:
                    return node
            return None
    
    def query_relations(self, entity_name: str, relation_type: str = None) -> List[Dict]:
        """
        查询实体的关系
        
        Args:
            entity_name: 实体名称
            relation_type: 关系类型（可选）
            
        Returns:
            关系列表
        """
        if relation_type:
            query = f"""
            MATCH (a {{name: $name}})-[r:{relation_type}]->(b)
            RETURN a, r, b
            """
        else:
            query = """
            MATCH (a {name: $name})-[r]->(b)
            RETURN a, r, b
            """
        
        results = self.neo4j.execute_query(query, {'name': entity_name})
        
        return [
            {
                'start': dict(result['a']),
                'relationship': dict(result['r']),
                'end': dict(result['b'])
            }
            for result in results
        ]
    
    def get_subgraph(self, entity_name: str, depth: int = 2) -> Dict:
        """
        获取实体的子图
        
        Args:
            entity_name: 实体名称
            depth: 深度
            
        Returns:
            子图数据
        """
        query = f"""
        MATCH path = (a {{name: $name}})-[*1..{depth}]-(b)
        RETURN path
        LIMIT 100
        """
        
        results = self.neo4j.execute_query(query, {'name': entity_name})
        
        nodes = []
        edges = []
        node_ids = set()
        
        for result in results:
            path = result['path']
            # 处理路径中的节点和关系
            # 这里需要根据实际返回的数据结构进行处理
        
        return {
            'nodes': nodes,
            'edges': edges
        }
    
    def close(self):
        """关闭连接"""
        self.neo4j.close()
        logging.info("知识图谱构建器已关闭")


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # 创建图谱构建器
    builder = GraphBuilder(
        neo4j_uri="bolt://localhost:7687",
        neo4j_user="neo4j",
        neo4j_password="password"
    )
    
    # 从目录构建图谱
    # builder.build_from_directory("data", clear_existing=True)
    
    # 关闭连接
    builder.close()


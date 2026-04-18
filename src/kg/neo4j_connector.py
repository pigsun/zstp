"""
Neo4j数据库连接器
"""
from typing import List, Dict, Optional
from neo4j import GraphDatabase
import logging
import re


class Neo4jConnector:
    """Neo4j数据库连接器类"""
    
    def __init__(self, uri: str, user: str, password: str):
        """
        初始化Neo4j连接
        
        Args:
            uri: Neo4j数据库URI
            user: 用户名
            password: 密码
        """
        self.uri = uri
        self.user = user
        self.password = password
        self.driver = None
        
        try:
            self.driver = GraphDatabase.driver(uri, auth=(user, password))
            logging.info(f"成功连接到Neo4j数据库: {uri}")
        except Exception as e:
            logging.error(f"连接Neo4j数据库失败: {str(e)}")
            raise
    
    @staticmethod
    def _convert_neo4j_types(value):
        """
        将 Neo4j 特殊类型转换为 Python 原生类型
        
        Args:
            value: Neo4j 返回的值
            
        Returns:
            转换后的 Python 原生类型
        """
        if value is None:
            return None
        
        # 检查是否是 Neo4j Node 对象
        if hasattr(value, '__class__') and value.__class__.__name__ == 'Node':
            return dict(value)
        
        # 检查是否是 Neo4j Relationship 对象
        if hasattr(value, '__class__') and value.__class__.__name__ == 'Relationship':
            return dict(value)
        
        # 检查是否是列表
        if isinstance(value, list):
            return [Neo4jConnector._convert_neo4j_types(item) for item in value]
        
        # 检查是否是字典
        if isinstance(value, dict):
            return {k: Neo4jConnector._convert_neo4j_types(v) for k, v in value.items()}
        
        # 其他类型直接返回
        return value
    
    def close(self):
        """关闭数据库连接"""
        if self.driver:
            self.driver.close()
            logging.info("Neo4j数据库连接已关闭")
    
    def test_connection(self) -> bool:
        """
        测试数据库连接
        
        Returns:
            连接是否成功
        """
        try:
            with self.driver.session() as session:
                result = session.run("RETURN 1")
                return result.single()[0] == 1
        except Exception as e:
            logging.error(f"测试连接失败: {str(e)}")
            return False
    
    def clear_database(self):
        """清空数据库（谨慎使用）"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            logging.info("数据库已清空")
    
    def create_node(self, label: str, properties: Dict) -> int:
        """
        创建节点
        
        Args:
            label: 节点标签
            properties: 节点属性
            
        Returns:
            节点ID
        """
        with self.driver.session() as session:
            query = f"""
            CREATE (n:{label} $properties)
            RETURN id(n) as node_id
            """
            result = session.run(query, properties=properties)
            return result.single()["node_id"]
    
    def create_or_merge_node(self, label: str, properties: Dict, unique_key: str = 'name') -> int:
        """
        创建或合并节点（如果已存在则不创建）
        
        Args:
            label: 节点标签
            properties: 节点属性
            unique_key: 唯一标识属性名
            
        Returns:
            节点ID
        """
        with self.driver.session() as session:
            query = f"""
            MERGE (n:{label} {{{unique_key}: $unique_value}})
            ON CREATE SET n = $properties
            ON MATCH SET n += $properties
            RETURN id(n) as node_id
            """
            result = session.run(
                query,
                unique_value=properties.get(unique_key),
                properties=properties
            )
            return result.single()["node_id"]
    
    def create_relationship(self, start_node_label: str, start_node_name: str,
                          end_node_label: str, end_node_name: str,
                          relationship_type: str, properties: Dict = None):
        """
        创建关系
        
        Args:
            start_node_label: 起始节点标签
            start_node_name: 起始节点名称
            end_node_label: 结束节点标签
            end_node_name: 结束节点名称
            relationship_type: 关系类型
            properties: 关系属性
        """
        with self.driver.session() as session:
            if properties:
                query = f"""
                MATCH (a:{start_node_label} {{name: $start_name}})
                MATCH (b:{end_node_label} {{name: $end_name}})
                MERGE (a)-[r:{relationship_type}]->(b)
                SET r = $properties
                """
                session.run(query, start_name=start_node_name, end_name=end_node_name, properties=properties)
            else:
                query = f"""
                MATCH (a:{start_node_label} {{name: $start_name}})
                MATCH (b:{end_node_label} {{name: $end_name}})
                MERGE (a)-[r:{relationship_type}]->(b)
                """
                session.run(query, start_name=start_node_name, end_name=end_node_name)
    
    def find_node(self, label: str, properties: Dict) -> Optional[Dict]:
        """
        查找节点
        
        Args:
            label: 节点标签
            properties: 查询属性
            
        Returns:
            节点信息
        """
        with self.driver.session() as session:
            # 构建WHERE子句
            where_clauses = [f"n.{key} = ${key}" for key in properties.keys()]
            where_str = " AND ".join(where_clauses)
            
            query = f"""
            MATCH (n:{label})
            WHERE {where_str}
            RETURN n
            LIMIT 1
            """
            result = session.run(query, **properties)
            record = result.single()
            
            if record:
                return dict(record["n"])
            return None
    
    def find_nodes_by_label(self, label: str, limit: int = 100) -> List[Dict]:
        """
        根据标签查找节点
        
        Args:
            label: 节点标签
            limit: 返回数量限制
            
        Returns:
            节点列表
        """
        with self.driver.session() as session:
            query = f"""
            MATCH (n:{label})
            RETURN n
            LIMIT {limit}
            """
            result = session.run(query)
            return [self._convert_neo4j_types(record["n"]) for record in result]
    
    def find_relationships(self, start_node_label: str, relationship_type: str,
                          end_node_label: str = None, limit: int = 100) -> List[Dict]:
        """
        查找关系
        
        Args:
            start_node_label: 起始节点标签
            relationship_type: 关系类型
            end_node_label: 结束节点标签（可选）
            limit: 返回数量限制
            
        Returns:
            关系列表
        """
        with self.driver.session() as session:
            if end_node_label:
                query = f"""
                MATCH (a:{start_node_label})-[r:{relationship_type}]->(b:{end_node_label})
                RETURN a, r, b
                LIMIT {limit}
                """
            else:
                query = f"""
                MATCH (a:{start_node_label})-[r:{relationship_type}]->(b)
                RETURN a, r, b
                LIMIT {limit}
                """
            
            result = session.run(query)
            return [
                {
                    'start': self._convert_neo4j_types(record["a"]),
                    'relationship': self._convert_neo4j_types(record["r"]),
                    'end': self._convert_neo4j_types(record["b"])
                }
                for record in result
            ]
    
    def execute_query(self, query: str, parameters: Dict = None) -> List[Dict]:
        """
        执行自定义Cypher查询
        
        Args:
            query: Cypher查询语句
            parameters: 查询参数
            
        Returns:
            查询结果
        """
        with self.driver.session() as session:
            result = session.run(query, parameters or {})
            records = []
            for record in result:
                record_dict = {}
                for key, value in record.items():
                    record_dict[key] = self._convert_neo4j_types(value)
                records.append(record_dict)
            return records
    
    def get_node_count(self, label: str = None) -> int:
        """
        获取节点数量
        
        Args:
            label: 节点标签（可选）
            
        Returns:
            节点数量
        """
        with self.driver.session() as session:
            if label:
                query = f"MATCH (n:{label}) RETURN count(n) as count"
            else:
                query = "MATCH (n) RETURN count(n) as count"
            
            result = session.run(query)
            return result.single()["count"]
    
    def get_relationship_count(self, relationship_type: str = None) -> int:
        """
        获取关系数量
        
        Args:
            relationship_type: 关系类型（可选）
            
        Returns:
            关系数量
        """
        with self.driver.session() as session:
            if relationship_type:
                query = f"MATCH ()-[r:{relationship_type}]->() RETURN count(r) as count"
            else:
                query = "MATCH ()-[r]->() RETURN count(r) as count"
            
            result = session.run(query)
            return result.single()["count"]
    
    def get_statistics(self) -> Dict:
        """
        获取图谱统计信息
        
        Returns:
            统计信息字典
        """
        stats = {
            'total_nodes': self.get_node_count(),
            'total_relationships': self.get_relationship_count(),
            'node_labels': {},
            'relationship_types': {}
        }
        
        # 统计各类型节点数量
        with self.driver.session() as session:
            result = session.run("MATCH (n) RETURN labels(n) as labels, count(n) as count")
            for record in result:
                label = record["labels"][0] if record["labels"] else "Unknown"
                stats['node_labels'][label] = record["count"]
            
            # 统计各类型关系数量
            result = session.run("MATCH ()-[r]->() RETURN type(r) as type, count(r) as count")
            for record in result:
                stats['relationship_types'][record["type"]] = record["count"]
        
        return stats
    
    def create_indexes(self):
        """创建索引以提高查询性能"""
        with self.driver.session() as session:
            # 为常用节点类型创建索引
            indexes = [
                "CREATE INDEX IF NOT EXISTS FOR (n:政策名称) ON (n.name)",
                "CREATE INDEX IF NOT EXISTS FOR (n:发文机关) ON (n.name)",
                "CREATE INDEX IF NOT EXISTS FOR (n:地区) ON (n.name)",
                "CREATE INDEX IF NOT EXISTS FOR (n:农作物) ON (n.name)",
                "CREATE INDEX IF NOT EXISTS FOR (n:产业) ON (n.name)",
                "CREATE INDEX IF NOT EXISTS FOR (n:组织机构) ON (n.name)",
                "CREATE INDEX IF NOT EXISTS FOR (n:政策文件) ON (n.name)",
                "CREATE INDEX IF NOT EXISTS FOR (n:政策文件) ON (n.publish_date)",
                "CREATE INDEX IF NOT EXISTS FOR (n:政策文件) ON (n.category)",
            ]

            for index_query in indexes:
                try:
                    session.run(index_query)
                    logging.info(f"创建索引: {index_query}")
                except Exception as e:
                    logging.warning(f"创建索引失败: {str(e)}")

    def search_policies(self, keyword: str = '', year: int = None, category: str = '', limit: int = 20) -> List[Dict]:
        """按关键词/年份/类别搜索政策文件"""
        query = """
        MATCH (p:政策文件)
        WHERE ($keyword = '' OR p.name CONTAINS $keyword OR coalesce(p.full_text, '') CONTAINS $keyword)
          AND ($category = '' OR coalesce(p.category, '') CONTAINS $category)
        RETURN p
        ORDER BY p.publish_date DESC
        LIMIT $limit
        """
        rows = self.execute_query(query, {
            'keyword': keyword,
            'category': category,
            'limit': limit,
        })
        if year is None:
            return [row['p'] for row in rows if row.get('p')]
        filtered = []
        for row in rows:
            policy = row.get('p') or {}
            publish_date = str(policy.get('publish_date', ''))
            match = re.search(r'(20\d{2})', publish_date)
            if match and int(match.group(1)) == int(year):
                filtered.append(policy)
        return filtered

    def get_policy_relations(self, policy_name: str, limit: int = 20) -> List[Dict]:
        """获取政策相关的一跳关系，用于证据和图谱展示"""
        query = """
        MATCH (p:政策文件 {name: $policy_name})-[r]-(n)
        RETURN type(r) AS relation, n.name AS target, labels(n) AS labels
        LIMIT $limit
        """
        return self.execute_query(query, {
            'policy_name': policy_name,
            'limit': limit,
        })

    def get_policy_timeline(self, start_year: int = None, end_year: int = None, topic: str = '') -> List[Dict]:
        """获取按年统计的政策时间线"""
        query = """
        MATCH (p:政策文件)
        WHERE ($topic = '' OR p.name CONTAINS $topic OR coalesce(p.full_text, '') CONTAINS $topic)
        RETURN p.publish_date AS publish_date
        LIMIT 1000
        """
        rows = self.execute_query(query, {'topic': topic})
        counter = {}
        for row in rows:
            publish_date = str(row.get('publish_date', ''))
            match = re.search(r'(20\d{2})', publish_date)
            if not match:
                continue
            year = int(match.group(1))
            if start_year and year < start_year:
                continue
            if end_year and year > end_year:
                continue
            counter[year] = counter.get(year, 0) + 1
        return [{'year': year, 'count': counter[year]} for year in sorted(counter.keys())]


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO)
    
    # 连接数据库
    connector = Neo4jConnector(
        uri="bolt://localhost:7687",
        user="neo4j",
        password="password"
    )
    
    # 测试连接
    if connector.test_connection():
        print("✓ 数据库连接成功")
        
        # 获取统计信息
        stats = connector.get_statistics()
        print(f"\n图谱统计信息：")
        print(f"  节点总数: {stats['total_nodes']}")
        print(f"  关系总数: {stats['total_relationships']}")
    else:
        print("✗ 数据库连接失败")
    
    connector.close()


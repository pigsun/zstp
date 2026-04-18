"""
检查数据库内容
"""
import logging
from config_neo4j import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
from src.kg.neo4j_connector import Neo4jConnector

logging.basicConfig(level=logging.INFO)

print("=" * 60)
print("数据库内容检查")
print("=" * 60)

try:
    # 连接数据库
    connector = Neo4jConnector(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    
    # 1. 获取统计信息
    print("\n[1] 数据库统计:")
    stats = connector.get_statistics()
    print(f"  节点总数: {stats['total_nodes']}")
    print(f"  关系总数: {stats['total_relationships']}")
    
    # 2. 查看节点类型
    print("\n[2] 节点类型分布:")
    for label, count in stats['node_labels'].items():
        print(f"  {label}: {count} 个")
    
    # 3. 查看关系类型
    print("\n[3] 关系类型分布:")
    for rel_type, count in stats['relationship_types'].items():
        print(f"  {rel_type}: {count} 条")
    
    # 4. 查看发文机关
    print("\n[4] 发文机关示例:")
    query = """
    MATCH (n:发文机关)
    RETURN n.name as name
    LIMIT 10
    """
    results = connector.execute_query(query)
    if results:
        for i, result in enumerate(results, 1):
            print(f"  {i}. {result['name']}")
    else:
        print("  ⚠ 没有找到发文机关节点")
    
    # 5. 查看政策名称
    print("\n[5] 政策名称示例:")
    query = """
    MATCH (n:政策名称)
    RETURN n.name as name
    LIMIT 10
    """
    results = connector.execute_query(query)
    if results:
        for i, result in enumerate(results, 1):
            print(f"  {i}. {result['name']}")
    else:
        print("  ⚠ 没有找到政策名称节点")
    
    # 6. 查看发布关系
    print("\n[6] 发布关系示例:")
    query = """
    MATCH (org)-[r:发布]->(policy)
    RETURN org.name as org, policy.name as policy
    LIMIT 5
    """
    results = connector.execute_query(query)
    if results:
        for i, result in enumerate(results, 1):
            print(f"  {i}. {result['org']} -> {result['policy']}")
    else:
        print("  ⚠ 没有找到发布关系")
    
    # 7. 搜索包含"农业"的节点
    print("\n[7] 包含'农业'的节点:")
    query = """
    MATCH (n)
    WHERE n.name CONTAINS '农业'
    RETURN labels(n) as labels, n.name as name
    LIMIT 10
    """
    results = connector.execute_query(query)
    if results:
        for i, result in enumerate(results, 1):
            label = result['labels'][0] if result['labels'] else 'Unknown'
            print(f"  {i}. [{label}] {result['name']}")
    else:
        print("  ⚠ 没有找到包含'农业'的节点")
    
    # 8. 搜索包含"农村"的节点
    print("\n[8] 包含'农村'的节点:")
    query = """
    MATCH (n)
    WHERE n.name CONTAINS '农村'
    RETURN labels(n) as labels, n.name as name
    LIMIT 10
    """
    results = connector.execute_query(query)
    if results:
        for i, result in enumerate(results, 1):
            label = result['labels'][0] if result['labels'] else 'Unknown'
            print(f"  {i}. [{label}] {result['name']}")
    else:
        print("  ⚠ 没有找到包含'农村'的节点")
    
    connector.close()
    
    print("\n" + "=" * 60)
    print("检查完成")
    print("=" * 60)
    
    # 给出建议
    if stats['total_nodes'] == 0:
        print("\n⚠ 警告: 数据库为空！")
        print("\n请运行以下命令构建知识图谱:")
        print("  python main.py")
    elif stats['total_nodes'] < 100:
        print(f"\n⚠ 提示: 数据量较少（仅 {stats['total_nodes']} 个节点）")
        print("这可能导致问答效果不佳。建议添加更多数据。")
    
except Exception as e:
    print(f"\n✗ 错误: {e}")
    import traceback
    traceback.print_exc()

input("\n按回车键退出...")


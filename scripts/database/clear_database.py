"""
清理并重建知识图谱
"""
import logging
from config_neo4j import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
from src.kg.neo4j_connector import Neo4jConnector

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

print("=" * 60)
print("清理数据库")
print("=" * 60)
print()
print("警告：此操作将删除数据库中的所有数据！")
print()

response = input("确认要清理数据库吗？(输入 y 或 yes 确认): ")

if response.lower() not in ['yes', 'y']:
    print("操作已取消")
    exit(0)

try:
    # 连接数据库
    connector = Neo4jConnector(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    
    print("\n正在清理数据库...")
    connector.clear_database()
    print("✓ 数据库已清空")
    
    # 验证
    stats = connector.get_statistics()
    print(f"\n当前节点数: {stats['total_nodes']}")
    print(f"当前关系数: {stats['total_relationships']}")
    
    connector.close()
    
    print("\n" + "=" * 60)
    print("清理完成")
    print("=" * 60)
    print("\n下一步：运行 python main.py 重新构建知识图谱")
    
except Exception as e:
    print(f"\n✗ 错误: {e}")
    import traceback
    traceback.print_exc()

input("\n按回车键退出...")

"""
从爬虫数据构建知识图谱
"""
import json
import logging
import sys
from pathlib import Path
from typing import List, Dict

# 添加项目根目录到路径
BASE_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.kg.neo4j_connector import Neo4jConnector
from config_neo4j import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


class CrawlerDataBuilder:
    """从爬虫数据构建知识图谱"""
    
    def __init__(self, neo4j_uri: str, neo4j_user: str, neo4j_password: str):
        self.neo4j = Neo4jConnector(neo4j_uri, neo4j_user, neo4j_password)
    
    def build_from_json(self, json_file: str):
        """
        从JSON文件构建知识图谱
        支持新的PolicyDocument数据格式
        
        Args:
            json_file: JSON文件路径
        """
        logging.info(f"从 {json_file} 构建知识图谱")
        
        # 读取JSON数据
        with open(json_file, 'r', encoding='utf-8') as f:
            policies = json.load(f)
        
        logging.info(f"读取到 {len(policies)} 条政策数据")
        
        # 构建图谱
        for i, policy in enumerate(policies, 1):
            try:
                # 兼容新旧数据格式
                policy_name = policy.get('title', '')
                if not policy_name:
                    continue
                
                logging.info(f"处理 {i}/{len(policies)}: {policy_name[:50]}...")
                
                # 创建政策文件节点（使用新字段）
                policy_props = {
                    'name': policy_name,
                    'doc_id': policy.get('doc_id', ''),
                    'doc_number': policy.get('doc_number', ''),
                    'publish_date': policy.get('publish_date', ''),
                    'implement_date': policy.get('implement_date', ''),
                    'status': policy.get('status', '有效'),
                    'category': policy.get('category', ''),
                    'url': policy.get('source_url', policy.get('url', '')),
                    'full_text': policy.get('full_text', '')[:500]
                }
                self.neo4j.create_or_merge_node('政策文件', policy_props)
                
                # 创建发文机关节点
                org_name = policy.get('issuing_org', '')
                if org_name:
                    org_props = {'name': org_name}
                    self.neo4j.create_or_merge_node('发文机关', org_props)
                    
                    # 创建发布关系
                    self.neo4j.create_relationship(
                        '发文机关', org_name,
                        '政策文件', policy_name,
                        '发布'
                    )
                
                # 创建地域节点
                region = policy.get('region', '')
                if region:
                    region_props = {'name': region}
                    self.neo4j.create_or_merge_node('地区', region_props)
                    
                    # 创建适用于关系
                    self.neo4j.create_relationship(
                        '政策文件', policy_name,
                        '地区', region,
                        '适用于'
                    )
                
                # 创建分类节点
                category = policy.get('category', '')
                if category:
                    category_props = {'name': category}
                    self.neo4j.create_or_merge_node('政策分类', category_props)
                    
                    # 创建属于关系
                    self.neo4j.create_relationship(
                        '政策文件', policy_name,
                        '政策分类', category,
                        '属于'
                    )
                
                # 创建时间节点
                publish_date = policy.get('publish_date', '')
                if publish_date:
                    time_props = {'name': publish_date}
                    self.neo4j.create_or_merge_node('时间', time_props)
                    
                    # 创建发布时间关系
                    self.neo4j.create_relationship(
                        '政策文件', policy_name,
                        '时间', publish_date,
                        '发布时间'
                    )
                
            except Exception as e:
                logging.error(f"处理政策失败: {e}")
                continue
        
        # 获取统计信息
        stats = self.neo4j.get_statistics()
        logging.info(f"\n构建完成！")
        logging.info(f"节点总数: {stats['total_nodes']}")
        logging.info(f"关系总数: {stats['total_relationships']}")
    
    def close(self):
        self.neo4j.close()


def main():
    """主函数"""
    print("=" * 60)
    print("从爬虫数据构建知识图谱")
    print("=" * 60)
    print()
    
    # 先检查Neo4j连接
    print("检查Neo4j连接...")
    try:
        test_conn = Neo4jConnector(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        stats = test_conn.get_statistics()  # 实际执行查询测试连接
        print(f"✓ Neo4j连接成功")
        print(f"  当前节点数: {stats['total_nodes']}")
        print(f"  当前关系数: {stats['total_relationships']}")
        print()
        
        # 询问是否清空数据库
        if stats['total_nodes'] > 0:
            clear = input("是否清空现有数据？(y/n): ").strip().lower()
            if clear == 'y':
                print("正在清空数据库...")
                test_conn.clear_database()
                print("✓ 数据库已清空")
                print()
        
        test_conn.close()
        
    except Exception as e:
        print("✗ Neo4j连接失败！")
        print(f"  错误: {e}")
        print()
        print("请先启动Neo4j数据库：")
        print("  1. 打开Neo4j Desktop")
        print("  2. 启动数据库")
        print("  3. 确认端口为7687")
        print()
        return
    
    # 选择数据文件
    print("请选择数据文件：")
    print("1. data/hebei_policies_all.json (快速模式，所有数据)")
    print("2. data/hebei_policies_all_full.json (完整模式，含全文)")
    print("3. 自定义路径")
    print()
    
    choice = input("请输入选项 (1/2/3): ").strip()
    
    if choice == '1':
        json_file = 'data/hebei_policies_all.json'
    elif choice == '2':
        json_file = 'data/hebei_policies_all_full.json'
    elif choice == '3':
        json_file = input("请输入文件路径: ").strip()
    else:
        print("无效选项")
        return
    
    # 检查文件是否存在
    import os
    if not os.path.exists(json_file):
        print(f"错误：文件不存在 - {json_file}")
        return
    
    try:
        # 创建构建器
        builder = CrawlerDataBuilder(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        
        # 构建图谱
        builder.build_from_json(json_file)
        
        # 关闭连接
        builder.close()
        
        print("\n" + "=" * 60)
        print("构建完成！")
        print("=" * 60)
        print("\n运行 start.bat 启动Web服务")
        
    except Exception as e:
        logging.error(f"构建失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()


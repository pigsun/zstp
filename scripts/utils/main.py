"""
主程序入口
"""
import os
import sys
import argparse
import logging
from pathlib import Path
from dotenv import load_dotenv

from src.kg.graph_builder import GraphBuilder
from src.qa.qa_system import QASystem
from config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, DATA_DIR

# 加载环境变量
load_dotenv()

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('knowledge_graph.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)


def build_knowledge_graph(data_dir: str, clear_existing: bool = False):
    """
    构建知识图谱
    
    Args:
        data_dir: 数据目录
        clear_existing: 是否清空现有数据
    """
    logging.info("=" * 60)
    logging.info("开始构建知识图谱")
    logging.info("=" * 60)
    
    try:
        # 创建图谱构建器
        builder = GraphBuilder(
            neo4j_uri=NEO4J_URI,
            neo4j_user=NEO4J_USER,
            neo4j_password=NEO4J_PASSWORD
        )
        
        # 测试连接
        if not builder.neo4j.test_connection():
            logging.error("无法连接到Neo4j数据库，请检查配置和服务状态")
            return
        
        logging.info("✓ Neo4j数据库连接成功")
        
        # 构建图谱
        builder.build_from_directory(data_dir, clear_existing=clear_existing)
        
        # 关闭连接
        builder.close()
        
        logging.info("=" * 60)
        logging.info("知识图谱构建完成！")
        logging.info("=" * 60)
        
    except Exception as e:
        logging.error(f"构建知识图谱时出错: {str(e)}", exc_info=True)
        sys.exit(1)


def start_qa_mode():
    """启动问答模式（命令行交互）"""
    logging.info("=" * 60)
    logging.info("启动智能问答系统（命令行模式）")
    logging.info("=" * 60)
    
    try:
        # 创建问答系统
        qa = QASystem(
            neo4j_uri=NEO4J_URI,
            neo4j_user=NEO4J_USER,
            neo4j_password=NEO4J_PASSWORD
        )
        
        # 测试连接
        if not qa.neo4j.test_connection():
            logging.error("无法连接到Neo4j数据库，请检查配置和服务状态")
            return
        
        logging.info("✓ Neo4j数据库连接成功")
        
        # 获取统计信息
        stats = qa.neo4j.get_statistics()
        logging.info(f"\n知识图谱统计信息：")
        logging.info(f"  节点总数: {stats['total_nodes']}")
        logging.info(f"  关系总数: {stats['total_relationships']}")
        
        print("\n" + "=" * 60)
        print("欢迎使用农业政策知识图谱智能问答系统！")
        print("=" * 60)
        print("\n示例问题：")
        print("  - 有哪些农业政策？")
        print("  - 农业农村部发布了哪些政策？")
        print("  - 水稻种植相关的政策有哪些？")
        print("  - 2020年的农业政策有哪些？")
        print("\n输入 'exit' 或 'quit' 退出系统\n")
        
        # 交互式问答
        while True:
            try:
                question = input("\n请输入您的问题: ").strip()
                
                if not question:
                    continue
                
                if question.lower() in ['exit', 'quit', '退出']:
                    print("\n感谢使用，再见！")
                    break
                
                # 获取答案
                result = qa.answer(question)
                
                print("\n" + "-" * 60)
                print("答案：")
                print(result['answer'])
                print("-" * 60)
                
            except KeyboardInterrupt:
                print("\n\n感谢使用，再见！")
                break
            except Exception as e:
                logging.error(f"处理问题时出错: {str(e)}")
                print(f"\n抱歉，处理问题时出错: {str(e)}")
        
        # 关闭连接
        qa.close()
        
    except Exception as e:
        logging.error(f"启动问答系统时出错: {str(e)}", exc_info=True)
        sys.exit(1)


def query_single_question(question: str):
    """
    查询单个问题
    
    Args:
        question: 问题
    """
    try:
        # 创建问答系统
        qa = QASystem(
            neo4j_uri=NEO4J_URI,
            neo4j_user=NEO4J_USER,
            neo4j_password=NEO4J_PASSWORD
        )
        
        # 测试连接
        if not qa.neo4j.test_connection():
            logging.error("无法连接到Neo4j数据库，请检查配置和服务状态")
            return
        
        # 获取答案
        result = qa.answer(question)
        
        print("\n" + "=" * 60)
        print(f"问题: {question}")
        print("=" * 60)
        print("\n答案：")
        print(result['answer'])
        print("\n" + "=" * 60)
        
        # 关闭连接
        qa.close()
        
    except Exception as e:
        logging.error(f"查询问题时出错: {str(e)}", exc_info=True)
        sys.exit(1)


def show_statistics():
    """显示知识图谱统计信息"""
    try:
        from src.kg.neo4j_connector import Neo4jConnector
        
        connector = Neo4jConnector(
            uri=NEO4J_URI,
            user=NEO4J_USER,
            password=NEO4J_PASSWORD
        )
        
        if not connector.test_connection():
            logging.error("无法连接到Neo4j数据库，请检查配置和服务状态")
            return
        
        stats = connector.get_statistics()
        
        print("\n" + "=" * 60)
        print("知识图谱统计信息")
        print("=" * 60)
        print(f"\n节点总数: {stats['total_nodes']}")
        print(f"关系总数: {stats['total_relationships']}")
        
        print("\n节点类型分布：")
        for label, count in stats['node_labels'].items():
            print(f"  {label}: {count}")
        
        print("\n关系类型分布：")
        for rel_type, count in stats['relationship_types'].items():
            print(f"  {rel_type}: {count}")
        
        print("\n" + "=" * 60)
        
        connector.close()
        
    except Exception as e:
        logging.error(f"获取统计信息时出错: {str(e)}", exc_info=True)
        sys.exit(1)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='农业政策知识图谱构建与智能问答系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法：
  # 构建知识图谱
  python main.py --mode build --data data
  
  # 构建知识图谱（清空现有数据）
  python main.py --mode build --data data --clear
  
  # 启动问答系统（命令行交互）
  python main.py --mode qa
  
  # 查询单个问题
  python main.py --mode query --question "有哪些农业政策？"
  
  # 显示统计信息
  python main.py --mode stats
  
  # 启动Web服务
  python app.py
        """
    )
    
    parser.add_argument(
        '--mode',
        type=str,
        choices=['build', 'qa', 'query', 'stats'],
        required=True,
        help='运行模式：build=构建图谱, qa=问答模式, query=单次查询, stats=统计信息'
    )
    
    parser.add_argument(
        '--data',
        type=str,
        default=str(DATA_DIR),
        help='数据目录路径（默认: data）'
    )
    
    parser.add_argument(
        '--clear',
        action='store_true',
        help='构建图谱时清空现有数据'
    )
    
    parser.add_argument(
        '--question',
        type=str,
        help='要查询的问题（仅在query模式下使用）'
    )
    
    args = parser.parse_args()
    
    # 根据模式执行相应操作
    if args.mode == 'build':
        if not os.path.exists(args.data):
            logging.error(f"数据目录不存在: {args.data}")
            sys.exit(1)
        build_knowledge_graph(args.data, args.clear)
    
    elif args.mode == 'qa':
        start_qa_mode()
    
    elif args.mode == 'query':
        if not args.question:
            logging.error("query模式需要提供 --question 参数")
            sys.exit(1)
        query_single_question(args.question)
    
    elif args.mode == 'stats':
        show_statistics()


if __name__ == '__main__':
    main()


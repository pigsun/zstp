"""
Web应用入口
"""
import os
import logging
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

from src.kg.graph_builder import GraphBuilder
from src.qa.improved_qa_system import ImprovedQASystem

# 加载环境变量
load_dotenv()

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# 创建Flask应用
app = Flask(__name__, 
            template_folder='web/templates',
            static_folder='web/static')
CORS(app)

# 配置
# 优先从 config_neo4j.py 读取，如果没有则从环境变量读取
try:
    from config_neo4j import NEO4J_URI as CONFIG_URI, NEO4J_USER as CONFIG_USER, NEO4J_PASSWORD as CONFIG_PASSWORD
    NEO4J_URI = os.getenv('NEO4J_URI', CONFIG_URI)
    NEO4J_USER = os.getenv('NEO4J_USER', CONFIG_USER)
    NEO4J_PASSWORD = os.getenv('NEO4J_PASSWORD', CONFIG_PASSWORD)
    logging.info("从 config_neo4j.py 加载配置")
except ImportError:
    NEO4J_URI = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    NEO4J_USER = os.getenv('NEO4J_USER', 'neo4j')
    NEO4J_PASSWORD = os.getenv('NEO4J_PASSWORD', 'password')
    logging.warning("未找到 config_neo4j.py，使用默认配置")

# 打印配置信息（用于调试）
logging.info(f"Neo4j配置: URI={NEO4J_URI}, USER={NEO4J_USER}")

# 初始化问答系统
qa_system = None
qa_system_error = None

def get_qa_system():
    """获取问答系统实例"""
    global qa_system, qa_system_error
    if qa_system is None:
        if qa_system_error is not None:
            # 如果之前初始化失败，抛出缓存的错误
            raise qa_system_error
        try:
            qa_system = ImprovedQASystem(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
            logging.info("改进的问答系统初始化成功")
        except Exception as e:
            logging.error(f"问答系统初始化失败: {str(e)}", exc_info=True)
            qa_system_error = e
            raise
    return qa_system


@app.route('/')
def index():
    """首页"""
    return render_template('index.html')


@app.route('/favicon.ico')
def favicon():
    """返回空的 favicon 避免 404 错误"""
    return '', 204


@app.route('/api/question', methods=['POST'])
def ask_question():
    """处理专家级问答请求"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': '请求数据为空'
            }), 400

        question = data.get('question', '').strip()

        if not question:
            return jsonify({
                'success': False,
                'error': '问题不能为空'
            }), 400

        qa = get_qa_system()
        result = qa.answer(question)

        return jsonify({
            'success': True,
            'question': question,
            'answer': result.get('answer', ''),
            'summary': result.get('summary', ''),
            'data': result.get('data', []),
            'count': result.get('count', 0),
            'intent': result.get('intent'),
            'query_understanding': result.get('query_understanding', {}),
            'evidence': result.get('evidence', []),
            'sources': result.get('sources', []),
            'graph': result.get('graph', {'nodes': [], 'edges': []}),
            'timeline': result.get('timeline', []),
            'recommendations': result.get('recommendations', []),
            'confidence': result.get('confidence', 0),
            'analysis_mode': result.get('analysis_mode', 'expert_hybrid_retrieval'),
            'analytics': result.get('analytics', {}),
            'special_analysis': result.get('special_analysis', {}),
            'user_role': result.get('query_understanding', {}).get('user_role', 'general'),
            'analysis_dimensions': result.get('query_understanding', {}).get('analysis_dimensions', []),
            'ai_enhanced': result.get('ai_enhanced', False),
        })

    except Exception as e:
        logging.error(f"处理问题时出错: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': f'服务器错误: {str(e)}'
        }), 500


@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """获取知识图谱统计信息"""
    try:
        qa = get_qa_system()
        stats = qa.neo4j.get_statistics()
        policy_count = stats.get('node_labels', {}).get('政策文件', 0)

        return jsonify({
            'success': True,
            'statistics': stats,
            'overview': {
                'policy_count': policy_count,
                'node_count': stats.get('total_nodes', 0),
                'relation_count': stats.get('total_relationships', 0),
            }
        })

    except Exception as e:
        logging.error(f"获取统计信息时出错: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': f'无法连接到数据库: {str(e)}'
        }), 500


@app.route('/api/analysis/trends', methods=['GET'])
def get_trend_analysis():
    """获取政策趋势分析"""
    try:
        qa = get_qa_system()
        start_year = request.args.get('start_year', type=int)
        end_year = request.args.get('end_year', type=int)
        topic = request.args.get('topic', '', type=str).strip()
        result = qa.get_trend_report(start_year=start_year, end_year=end_year, topic=topic)
        return jsonify(result)
    except Exception as e:
        logging.error(f"获取趋势分析时出错: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/entity/<entity_name>', methods=['GET'])
def get_entity_info(entity_name):
    """获取实体详细信息"""
    try:
        qa = get_qa_system()
        
        # 查询实体节点
        query = """
        MATCH (n)
        WHERE n.name = $name
        RETURN n
        LIMIT 1
        """
        results = qa.neo4j.execute_query(query, {'name': entity_name})
        
        if not results:
            return jsonify({
                'success': False,
                'error': '实体不存在'
            }), 404
        
        node = results[0]['n']
        
        # 查询实体的关系
        query = """
        MATCH (a {name: $name})-[r]->(b)
        RETURN type(r) as relation, b.name as target, labels(b) as target_type
        UNION
        MATCH (a)-[r]->(b {name: $name})
        RETURN type(r) as relation, a.name as target, labels(a) as target_type
        """
        relations = qa.neo4j.execute_query(query, {'name': entity_name})
        
        return jsonify({
            'success': True,
            'entity': node,
            'relations': relations
        })
        
    except Exception as e:
        logging.error(f"获取实体信息时出错: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/graph/<entity_name>', methods=['GET'])
def get_entity_graph(entity_name):
    """获取实体或主题的关系图谱数据"""
    try:
        qa = get_qa_system()

        result = qa.answer(entity_name)
        graph = result.get('graph', {'nodes': [], 'edges': []})
        if graph.get('nodes'):
            return jsonify({
                'success': True,
                'nodes': graph.get('nodes', []),
                'edges': graph.get('edges', [])
            })

        query = f"""
        MATCH (a {{name: $name}})
        OPTIONAL MATCH (a)-[r]-(b)
        RETURN a, r, b
        LIMIT 50
        """
        results = qa.neo4j.execute_query(query, {'name': entity_name})

        nodes = {}
        edges = []

        for result in results:
            if 'a' in result and result['a']:
                node_a = result['a']
                node_id_a = node_a['name']
                if node_id_a not in nodes:
                    nodes[node_id_a] = {
                        'id': node_id_a,
                        'name': node_a['name'],
                        'properties': node_a
                    }

            if 'b' in result and result['b']:
                node_b = result['b']
                node_id_b = node_b['name']
                if node_id_b not in nodes:
                    nodes[node_id_b] = {
                        'id': node_id_b,
                        'name': node_b['name'],
                        'properties': node_b
                    }

                if 'r' in result and result['r']:
                    edges.append({
                        'source': node_id_a,
                        'target': node_id_b,
                        'relation': result['r'].type if hasattr(result['r'], 'type') else 'unknown'
                    })

        return jsonify({
            'success': True,
            'nodes': list(nodes.values()),
            'edges': edges
        })

    except Exception as e:
        logging.error(f"获取图谱数据时出错: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/search', methods=['GET'])
def search_entities():
    """搜索实体"""
    try:
        keyword = request.args.get('keyword', '').strip()
        limit = request.args.get('limit', 20, type=int)
        
        if not keyword:
            return jsonify({
                'success': False,
                'error': '搜索关键词不能为空'
            }), 400
        
        qa = get_qa_system()
        
        # 搜索包含关键词的实体
        query = """
        MATCH (n)
        WHERE n.name CONTAINS $keyword
        RETURN n, labels(n) as labels
        LIMIT $limit
        """
        results = qa.neo4j.execute_query(query, {'keyword': keyword, 'limit': limit})
        
        entities = []
        for result in results:
            entities.append({
                'name': result['n']['name'],
                'type': result['labels'][0] if result['labels'] else 'Unknown',
                'properties': result['n']
            })
        
        return jsonify({
            'success': True,
            'entities': entities,
            'count': len(entities)
        })
        
    except Exception as e:
        logging.error(f"搜索实体时出错: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/ai/chat', methods=['POST'])
def ai_chat():
    """
    纯 DeepSeek 对话接口（不依赖知识图谱）
    适合用于自由问答、政策解读建议等场景
    """
    try:
        from src.ai.deepseek_client import DeepSeekClient
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': '请求数据为空'}), 400

        question = data.get('question', '').strip()
        history = data.get('history', [])  # 可选：多轮历史 [{"role":"user","content":"..."}, ...]

        if not question:
            return jsonify({'success': False, 'error': '问题不能为空'}), 400

        client = DeepSeekClient()
        if not client.available:
            return jsonify({
                'success': False,
                'error': 'DeepSeek API 未配置，请在 .env 文件中设置 DEEPSEEK_API_KEY'
            }), 503

        system_prompt = (
            "你是河北省农业政策智能助手，熟悉农业政策、法规和农业生产知识。"
            "请用简洁、专业的中文回答用户问题，适当使用 Markdown 格式。"
        )
        messages = [{"role": "system", "content": system_prompt}]
        # 加入历史记录（最多保留最近6轮）
        for msg in history[-12:]:
            if msg.get('role') in ('user', 'assistant') and msg.get('content'):
                messages.append({'role': msg['role'], 'content': msg['content']})
        messages.append({"role": "user", "content": question})

        answer = client.chat(messages, temperature=0.7, max_tokens=2048)
        if answer is None:
            return jsonify({'success': False, 'error': 'AI 调用失败，请稍后重试'}), 500

        return jsonify({'success': True, 'answer': answer, 'source': 'deepseek'})

    except Exception as e:
        logging.error(f"AI 对话接口出错: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': f'服务器错误: {str(e)}'}), 500


@app.route('/api/ai/status', methods=['GET'])
def ai_status():
    """查询 DeepSeek 集成状态"""
    from src.ai.deepseek_client import DeepSeekClient
    client = DeepSeekClient()
    return jsonify({
        'success': True,
        'deepseek_available': client.available,
        'model': client.model if client.available else None
    })


@app.errorhandler(404)
def not_found(error):
    """404错误处理"""
    return jsonify({
        'success': False,
        'error': '页面不存在'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """500错误处理"""
    return jsonify({
        'success': False,
        'error': '服务器内部错误'
    }), 500


if __name__ == '__main__':
    # 启动应用
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )


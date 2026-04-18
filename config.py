"""
配置文件
"""
import os
from pathlib import Path

# 项目根目录
BASE_DIR = Path(__file__).parent

# 数据目录
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
MODELS_DIR = BASE_DIR / "models"

# 创建必要的目录
OUTPUT_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

# Neo4j数据库配置
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "12345Liu!!")

# 文档解析配置
SUPPORTED_FORMATS = ['.pdf', '.doc', '.docx', '.wps']

# NLP配置
# 农业政策领域实体类型
ENTITY_TYPES = [
    "政策名称",      # 政策文件名称
    "发文机关",      # 发布政策的机关
    "时间",          # 政策发布时间、实施时间
    "地区",          # 政策适用地区
    "农作物",        # 农作物种类
    "补贴金额",      # 补贴、资金数额
    "产业",          # 农业产业类型
    "技术",          # 农业技术
    "组织机构",      # 相关组织机构
    "法律法规",      # 相关法律法规
]

# 关系类型
RELATION_TYPES = [
    "发布",          # 机关-发布->政策
    "适用于",        # 政策-适用于->地区
    "涉及",          # 政策-涉及->产业/农作物
    "规定",          # 政策-规定->补贴金额
    "引用",          # 政策-引用->法律法规
    "实施时间",      # 政策-实施时间->时间
    "管理",          # 机构-管理->产业
    "应用",          # 技术-应用->产业/农作物
]

# Web服务配置
WEB_HOST = "0.0.0.0"
WEB_PORT = 5000
DEBUG = True

# DeepSeek AI 配置
# 请在 .env 文件或环境变量中设置 DEEPSEEK_API_KEY
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
# 控制哪些场景启用 AI 增强（可按需关闭以节省 API 额度）
DEEPSEEK_ENHANCE_SEARCH = True   # 关键词搜索结果由 AI 汇总
DEEPSEEK_ENHANCE_ANALYSIS = True  # 政策分析报告由 AI 深度解读
DEEPSEEK_ENABLE_CHAT = True       # 启用纯 AI 对话兜底（无图谱结果时）


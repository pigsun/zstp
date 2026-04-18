# 农业政策知识图谱系统 - 快速开始指南

## 系统要求

- Python 3.8+
- Neo4j 数据库 4.0+
- 8GB+ RAM（推荐）

## 安装步骤

### 1. 安装Python依赖

```bash
pip install -r requirements.txt
```

### 2. 安装和配置Neo4j

#### Windows系统：
1. 下载Neo4j Desktop: https://neo4j.com/download/
2. 安装并启动Neo4j Desktop
3. 创建新的数据库项目
4. 设置密码（记住这个密码）
5. 启动数据库

#### Linux/Mac系统：
```bash
# 使用Docker安装（推荐）
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/your_password \
  neo4j:latest
```

### 3. 配置环境变量

创建 `.env` 文件（或直接修改 `config.py`）：

```
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password_here
```

## 使用方法

### 方式一：命令行模式

#### 1. 构建知识图谱

```bash
# 从data目录构建知识图谱
python main.py --mode build --data data

# 清空现有数据重新构建
python main.py --mode build --data data --clear
```

#### 2. 查看统计信息

```bash
python main.py --mode stats
```

#### 3. 命令行问答

```bash
python main.py --mode qa
```

然后输入问题，例如：
- 有哪些农业政策？
- 农业农村部发布了哪些政策？
- 水稻种植相关的政策有哪些？

#### 4. 单次查询

```bash
python main.py --mode query --question "有哪些农业补贴政策？"
```

### 方式二：Web界面模式（推荐）

#### 1. 先构建知识图谱（如果还没构建）

```bash
python main.py --mode build --data data
```

#### 2. 启动Web服务

```bash
python app.py
```

#### 3. 访问系统

在浏览器中打开：http://localhost:5000

## 功能说明

### 1. 文档解析
- 支持PDF、DOC、DOCX、WPS格式
- 自动提取文档内容和元数据

### 2. 知识抽取
- 实体识别：政策名称、发文机关、地区、农作物、产业等
- 关系抽取：发布、适用于、涉及、规定等

### 3. 知识图谱
- 使用Neo4j图数据库存储
- 支持复杂关系查询
- 可视化展示

### 4. 智能问答
- 自然语言问题理解
- 基于图谱的答案生成
- 支持多种问题类型

## 常见问题

### Q1: 无法连接到Neo4j数据库

**解决方法：**
1. 确认Neo4j服务已启动
2. 检查端口7687是否被占用
3. 验证用户名和密码是否正确
4. 在Neo4j浏览器中测试连接：http://localhost:7474

### Q2: 文档解析失败

**解决方法：**
1. 确认文档格式是否支持（PDF、DOC、DOCX、WPS）
2. 检查文档是否损坏
3. 对于扫描版PDF，需要OCR处理（当前版本不支持）

### Q3: 实体识别效果不好

**解决方法：**
1. 在 `src/nlp/entity_recognizer.py` 中添加自定义词典
2. 调整实体识别规则
3. 增加训练数据

### Q4: Web界面无法访问

**解决方法：**
1. 确认Flask服务已启动
2. 检查端口5000是否被占用
3. 尝试访问 http://127.0.0.1:5000
4. 检查防火墙设置

## 项目结构

```
Knowledge_Graph2/
├── data/                   # 政策文档数据（66个文档）
├── src/                    # 源代码
│   ├── parser/            # 文档解析模块
│   ├── nlp/               # NLP处理模块
│   ├── kg/                # 知识图谱模块
│   ├── qa/                # 问答系统模块
│   └── utils/             # 工具函数
├── web/                    # Web界面
│   ├── static/            # 静态资源（CSS、JS）
│   └── templates/         # HTML模板
├── output/                 # 输出结果
├── models/                 # 模型文件
├── config.py              # 配置文件
├── main.py                # 主程序入口
├── app.py                 # Web服务入口
├── requirements.txt       # Python依赖
└── README.md             # 项目说明
```

## 性能优化建议

1. **大量文档处理**：分批处理，避免内存溢出
2. **查询优化**：在Neo4j中创建索引（自动创建）
3. **并发处理**：使用多进程处理文档解析
4. **缓存机制**：对常见问题进行缓存

## 扩展开发

### 添加新的实体类型

编辑 `config.py`：
```python
ENTITY_TYPES = [
    "政策名称",
    "发文机关",
    # 添加新类型
    "新实体类型",
]
```

### 添加新的关系类型

编辑 `config.py`：
```python
RELATION_TYPES = [
    "发布",
    "适用于",
    # 添加新关系
    "新关系类型",
]
```

### 自定义问题模板

编辑 `src/qa/qa_system.py` 中的 `question_patterns`。

## 技术支持

如有问题，请查看：
1. 日志文件：`knowledge_graph.log`
2. Neo4j日志：Neo4j安装目录下的logs文件夹
3. 浏览器控制台（Web界面问题）

## 许可证

MIT License

## 致谢

本项目使用了以下开源项目：
- Neo4j - 图数据库
- Flask - Web框架
- Jieba - 中文分词
- ECharts - 数据可视化
- PaddleNLP - 自然语言处理

---

祝您使用愉快！🌾


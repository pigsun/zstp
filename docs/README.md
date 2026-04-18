# 农业政策知识图谱系统

## 🎯 项目概述

这是一个基于知识图谱的农业政策智能问答系统，通过爬虫自动获取河北省农业农村厅的政策数据，使用Neo4j构建知识图谱，并提供Web界面进行智能问答。

## ✨ 核心功能

1. **爬虫数据采集** - 自动从官网爬取最新政策
2. **知识图谱构建** - 自动提取实体和关系
3. **智能问答系统** - 基于图谱的自然语言问答
4. **Web可视化界面** - 直观的问答和数据展示

## 🚀 快速开始

### 一键启动Web服务
```bash
启动服务.bat
```
然后访问：http://localhost:5000

### 爬取新数据
```bash
爬取数据.bat
```

### 构建知识图谱
```bash
构建图谱.bat
```

### 一键完成（爬取+构建）
```bash
build_with_crawler.bat
```

## 📊 当前状态

- ✅ Neo4j数据库已连接
- ✅ 已有148个节点，308个关系
- ✅ Web服务运行在 http://localhost:5000
- ✅ 数据来源：河北省农业农村厅

## 📁 核心文件

### 启动脚本（中文）
- `启动服务.bat` - 启动Web服务
- `爬取数据.bat` - 运行爬虫
- `构建图谱.bat` - 构建知识图谱

### 启动脚本（英文）
- `build_with_crawler.bat` - 一键爬取并构建
- `check_data.bat` - 查看数据统计
- `install_crawler_deps.bat` - 安装爬虫依赖

### Python核心文件
- `app.py` - Web应用入口
- `crawler.py` - 爬虫脚本
- `build_from_crawler.py` - 从爬虫数据构建图谱
- `main.py` - 命令行入口
- `clear_database.py` - 清空数据库
- `check_data.py` - 数据统计

### 配置文件
- `config_neo4j.py` - Neo4j连接配置
- `config.py` - 系统配置
- `requirements.txt` - Python依赖

### 文档
- `README.md` - 项目说明
- `使用指南.md` - 详细使用指南
- `CRAWLER_GUIDE.md` - 爬虫使用指南
- `QUICKSTART.md` - 快速开始

## 🔧 技术栈

- **后端**: Python 3.8+, Flask
- **数据库**: Neo4j 图数据库
- **爬虫**: requests, BeautifulSoup
- **NLP**: PaddleNLP, Jieba
- **前端**: HTML5, JavaScript, ECharts

## 💡 使用示例

### Web界面问答
访问 http://localhost:5000，输入问题：
- "河北省农业农村厅发布了哪些政策？"
- "2026年的农业政策有哪些？"
- "关于揭榜挂帅的政策"

### 命令行模式
```bash
# 激活环境
conda activate zstp

# 查看数据统计
python check_data.py

# 命令行问答
python main.py --mode qa
```

## 📦 数据文件

### 爬虫数据（JSON格式）
- `data/hebei_policies_list.json` - 河北省政策列表
- `data/hebei_policies_detailed.json` - 详细政策信息
- `data/hebei_policies_smart_list.json` - 智能爬取列表
- `data/hebei_policies_enhanced_list.json` - 增强版列表

### 文档数据（可选）
- `data/*.pdf` - PDF政策文档
- `data/*.doc, *.docx` - Word文档

## 🔄 工作流程

1. **爬取数据** → 运行 `爬取数据.bat`
2. **构建图谱** → 运行 `构建图谱.bat`
3. **启动服务** → 运行 `启动服务.bat`
4. **访问系统** → 浏览器打开 http://localhost:5000

## ⚙️ 环境配置

### Conda环境
```bash
conda activate zstp
```

### Neo4j配置
- URI: bolt://localhost:7687
- 用户: neo4j
- 密码: 12345Liu!!

### 依赖安装
```bash
pip install -r requirements.txt
```

## 📈 知识图谱结构

### 实体类型
- 政策名称、发文机关、时间、地区
- 农作物、补贴金额、产业、技术
- 组织机构、法律法规

### 关系类型
- 发布、适用于、涉及、规定
- 引用、实施时间、管理、应用

## 🎓 项目特点

✅ **自动化** - 爬虫自动获取数据，无需手动下载
✅ **结构化** - 数据清晰，实体关系明确
✅ **可扩展** - 易于添加新的数据源和实体类型
✅ **易用性** - 简单的批处理脚本，一键启动
✅ **智能化** - 基于知识图谱的智能问答

## 📝 注意事项

1. 确保Neo4j服务已启动
2. 使用conda环境 `zstp`
3. 爬虫需要网络连接
4. 首次使用建议先查看 `使用指南.md`

## 🔗 相关链接

- Neo4j官网: https://neo4j.com/
- 河北省农业农村厅: http://nync.hebei.gov.cn/

---

**开发环境**: Windows + Anaconda (zstp)  
**数据库**: Neo4j  
**框架**: Flask + Neo4j + PaddleNLP  
**项目类型**: 毕业设计 - 农业政策知识图谱与智能问答系统

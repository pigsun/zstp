// 主JavaScript文件

// 全局变量
let graphChart = null;
let currentEntity = null;

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

// 初始化应用
function initializeApp() {
    // 加载统计信息
    loadStatistics();
    
    // 初始化图谱
    initGraph();
    
    // 绑定事件
    bindEvents();
}

// 绑定事件
function bindEvents() {
    // 提问按钮
    document.getElementById('askButton').addEventListener('click', askQuestion);
    
    // 回车提问
    document.getElementById('questionInput').addEventListener('keypress', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            askQuestion();
        }
    });
    
    // 示例问题按钮
    document.querySelectorAll('.example-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const question = this.getAttribute('data-question');
            document.getElementById('questionInput').value = question;
            askQuestion();
        });
    });
    
    // 搜索按钮
    document.getElementById('searchButton').addEventListener('click', searchEntities);
    
    // 回车搜索
    document.getElementById('searchInput').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            e.preventDefault();
            searchEntities();
        }
    });
}

// 加载统计信息
async function loadStatistics() {
    try {
        const response = await fetch('/api/statistics');
        const data = await response.json();
        
        if (data.success) {
            const stats = data.statistics;
            document.getElementById('nodeCount').textContent = stats.total_nodes || 0;
            document.getElementById('relationCount').textContent = stats.total_relationships || 0;
        }
    } catch (error) {
        console.error('加载统计信息失败:', error);
    }
}

// 提问
async function askQuestion() {
    const questionInput = document.getElementById('questionInput');
    const question = questionInput.value.trim();
    
    if (!question) {
        alert('请输入问题');
        return;
    }
    
    // 禁用按钮
    const askButton = document.getElementById('askButton');
    askButton.disabled = true;
    askButton.innerHTML = '<span class="loading"></span> 思考中...';
    
    // 添加问题到对话历史
    addMessageToHistory('question', question);
    
    try {
        const response = await fetch('/api/question', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ question: question })
        });
        
        const data = await response.json();
        
        if (data.success) {
            // 添加答案到对话历史
            addMessageToHistory('answer', data.answer);
            
            // 清空输入框
            questionInput.value = '';
        } else {
            addMessageToHistory('answer', '抱歉，处理问题时出错：' + data.error);
        }
    } catch (error) {
        console.error('提问失败:', error);
        addMessageToHistory('answer', '抱歉，网络连接失败，请检查服务器是否启动。');
    } finally {
        // 恢复按钮
        askButton.disabled = false;
        askButton.textContent = '提问';
    }
}

// 添加消息到对话历史
function addMessageToHistory(type, content) {
    const chatHistory = document.getElementById('chatHistory');
    
    // 移除欢迎消息
    const welcomeMessage = chatHistory.querySelector('.welcome-message');
    if (welcomeMessage) {
        welcomeMessage.remove();
    }
    
    // 创建消息元素
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message';
    
    const now = new Date();
    const timeStr = now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
    
    if (type === 'question') {
        messageDiv.innerHTML = `
            <div class="message-question">
                ${escapeHtml(content)}
                <div class="message-time">${timeStr}</div>
            </div>
        `;
    } else {
        messageDiv.innerHTML = `
            <div class="message-answer">
                ${escapeHtml(content)}
                <div class="message-time">${timeStr}</div>
            </div>
        `;
    }
    
    chatHistory.appendChild(messageDiv);
    
    // 滚动到底部
    chatHistory.scrollTop = chatHistory.scrollHeight;
}

// 搜索实体
async function searchEntities() {
    const searchInput = document.getElementById('searchInput');
    const keyword = searchInput.value.trim();
    
    if (!keyword) {
        alert('请输入搜索关键词');
        return;
    }
    
    try {
        const response = await fetch(`/api/search?keyword=${encodeURIComponent(keyword)}`);
        const data = await response.json();
        
        if (data.success) {
            displaySearchResults(data.entities);
        } else {
            alert('搜索失败：' + data.error);
        }
    } catch (error) {
        console.error('搜索失败:', error);
        alert('搜索失败，请检查网络连接');
    }
}

// 显示搜索结果
function displaySearchResults(entities) {
    const resultsDiv = document.getElementById('searchResults');
    resultsDiv.innerHTML = '';
    
    if (entities.length === 0) {
        resultsDiv.innerHTML = '<p style="padding: 15px; text-align: center; color: #7f8c8d;">未找到相关实体</p>';
        return;
    }
    
    entities.forEach(entity => {
        const itemDiv = document.createElement('div');
        itemDiv.className = 'search-result-item';
        itemDiv.innerHTML = `
            <div class="result-name">${escapeHtml(entity.name)}</div>
            <div class="result-type">${escapeHtml(entity.type)}</div>
        `;
        
        itemDiv.addEventListener('click', () => {
            loadEntityGraph(entity.name);
            currentEntity = entity.name;
        });
        
        resultsDiv.appendChild(itemDiv);
    });
}

// 初始化图谱
function initGraph() {
    const chartDom = document.getElementById('graphChart');
    graphChart = echarts.init(chartDom);
    
    const option = {
        title: {
            text: '知识图谱',
            left: 'center',
            top: 20,
            textStyle: {
                color: '#2d5016',
                fontSize: 18,
                fontWeight: 'bold'
            }
        },
        tooltip: {
            formatter: function(params) {
                if (params.dataType === 'node') {
                    return `<strong>${params.data.name}</strong><br/>类型: ${params.data.category || '未知'}`;
                } else if (params.dataType === 'edge') {
                    return `${params.data.source} → ${params.data.target}<br/>关系: ${params.data.relation || '未知'}`;
                }
            }
        },
        legend: [{
            data: ['政策名称', '发文机关', '地区', '农作物', '产业', '组织机构', '技术', '法律法规', '其他'],
            orient: 'vertical',
            left: 10,
            top: 60,
            textStyle: {
                fontSize: 12
            }
        }],
        series: [{
            type: 'graph',
            layout: 'force',
            data: [],
            links: [],
            categories: [
                { name: '政策名称', itemStyle: { color: '#2d5016' } },
                { name: '发文机关', itemStyle: { color: '#6b8e23' } },
                { name: '地区', itemStyle: { color: '#ff8c42' } },
                { name: '农作物', itemStyle: { color: '#4a90e2' } },
                { name: '产业', itemStyle: { color: '#9b59b6' } },
                { name: '组织机构', itemStyle: { color: '#e74c3c' } },
                { name: '技术', itemStyle: { color: '#1abc9c' } },
                { name: '法律法规', itemStyle: { color: '#f39c12' } },
                { name: '其他', itemStyle: { color: '#95a5a6' } }
            ],
            roam: true,
            label: {
                show: true,
                position: 'right',
                formatter: '{b}',
                fontSize: 11
            },
            labelLayout: {
                hideOverlap: true
            },
            emphasis: {
                focus: 'adjacency',
                label: {
                    fontSize: 14,
                    fontWeight: 'bold'
                }
            },
            force: {
                repulsion: 500,
                edgeLength: 150,
                gravity: 0.1
            },
            edgeSymbol: ['none', 'arrow'],
            edgeSymbolSize: 8,
            edgeLabel: {
                fontSize: 10,
                formatter: function(params) {
                    return params.data.relation || '';
                }
            },
            lineStyle: {
                color: 'source',
                curveness: 0.2,
                width: 2
            }
        }]
    };
    
    graphChart.setOption(option);
    
    // 响应式
    window.addEventListener('resize', function() {
        graphChart.resize();
    });
}

// 加载实体图谱
async function loadEntityGraph(entityName) {
    try {
        const response = await fetch(`/api/graph/${encodeURIComponent(entityName)}`);
        const data = await response.json();
        
        if (data.success) {
            updateGraph(data.nodes, data.edges);
        } else {
            alert('加载图谱失败：' + data.error);
        }
    } catch (error) {
        console.error('加载图谱失败:', error);
        alert('加载图谱失败，请检查网络连接');
    }
}

// 更新图谱
function updateGraph(nodes, edges) {
    if (!graphChart) return;
    
    // 转换节点数据
    const graphNodes = nodes.map(node => {
        // 确定节点类别
        let category = '其他';
        const nodeType = node.properties.type || '';
        
        const categoryMap = {
            '政策名称': '政策名称',
            '发文机关': '发文机关',
            '地区': '地区',
            '农作物': '农作物',
            '产业': '产业',
            '组织机构': '组织机构',
            '技术': '技术',
            '法律法规': '法律法规'
        };
        
        category = categoryMap[nodeType] || '其他';
        
        return {
            id: node.id,
            name: node.name,
            category: category,
            symbolSize: node.id === currentEntity ? 50 : 30,
            itemStyle: node.id === currentEntity ? {
                borderColor: '#ff8c42',
                borderWidth: 3
            } : {}
        };
    });
    
    // 转换边数据
    const graphEdges = edges.map(edge => ({
        source: edge.source,
        target: edge.target,
        relation: edge.relation
    }));
    
    // 更新图谱
    graphChart.setOption({
        series: [{
            data: graphNodes,
            links: graphEdges
        }]
    });
}

// HTML转义
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}


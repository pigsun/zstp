# -*- coding: utf-8 -*-
"""
河北省农业政策知识图谱爬虫 - 专业版
面向农业政策文献的知识图谱构建与智能问答研究

基于政策知识图谱本体设计，包含：
- 核心实体：政策文件、政策条款、发布机构、适用对象、政策主题等
- 关键属性：文号、发布日期、实施日期、有效期、状态等
- 核心关系：包含、替代、依据、引用等
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import logging
from typing import List, Dict, Optional
import re
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


class PolicyEntity:
    """政策实体数据结构"""
    
    @staticmethod
    def create_policy_document(
        title: str,
        url: str,
        category: str,
        doc_number: str = "",
        publish_date: str = "",
        implement_date: str = "",
        expiry_date: str = "",
        status: str = "有效",
        issuing_org: str = "河北省农业农村厅",
        region: str = "河北省",
        full_text: str = "",
        source_url: str = ""
    ) -> Dict:
        """
        创建政策文件实体
        
        核心属性：
        - doc_id: 唯一标识符
        - title: 完整标题
        - doc_number: 文号（极重要）
        - publish_date: 发布日期
        - implement_date: 实施日期
        - expiry_date: 失效日期
        - status: 当前状态（有效、废止、部分废止、尚未实施）
        - issuing_org: 发布机构
        - region: 地域范围
        - category: 政策分类（法规规章、政策文件等）
        - full_text: 全文内容
        - source_url: 原始链接
        """
        doc_id = f"POL-HB-{int(time.time())}"
        
        return {
            "entity_type": "PolicyDocument",
            "doc_id": doc_id,
            "title": title,
            "doc_number": doc_number,
            "publish_date": publish_date,
            "implement_date": implement_date,
            "expiry_date": expiry_date or "长期有效",
            "status": status,
            "issuing_org": issuing_org,
            "region": region,
            "category": category,
            "full_text": full_text,
            "source_url": source_url or url,
            "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }


class HebeiPolicyCrawler:
    """河北省农业政策爬虫 - 专业版"""
    
    # 数据源配置
    SOURCES = {
        '法规规章': 'https://nync.hebei.gov.cn/html/www/xxgkzl/falfg/index.html',
        '政策文件': 'https://nync.hebei.gov.cn/html/www/xxgkzl/zhengcfg/index.html',
        '政策解读': 'https://nync.hebei.gov.cn/html/www/indexzcjd/index.html',
        '规范性文件': 'https://nync.hebei.gov.cn/html/www/xxgkzl/guifxwj/index.html',
        '其他文件': 'https://nync.hebei.gov.cn/html/www/xxgkzl/tgfxwj/index.html'
    }
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def extract_doc_number(self, text: str) -> str:
        """
        提取文号
        常见格式：冀农〔2023〕12号、国发〔2023〕12号
        """
        patterns = [
            r'[冀国豫鲁苏浙闽粤川渝陕甘青宁新藏桂黔滇琼津沪京晋蒙辽吉黑皖赣湘鄂粤桂琼渝川贵云陕甘青宁新藏港澳台][农政发办]?〔\d{4}〕\d+号',
            r'[A-Z]+〔\d{4}〕\d+号',
            r'\d{4}年第\d+号',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        return ""
    
    def extract_date(self, text: str) -> str:
        """
        提取日期
        格式：2023年5月20日、2023-05-20
        """
        patterns = [
            r'(\d{4})年(\d{1,2})月(\d{1,2})日',
            r'(\d{4})-(\d{1,2})-(\d{1,2})',
            r'(\d{4})\.(\d{1,2})\.(\d{1,2})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                year, month, day = match.groups()
                return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        return ""
    
    def crawl_policy_detail(self, url: str) -> Dict:
        """
        爬取政策详情页，提取完整信息
        
        返回：
        - full_text: 全文内容
        - doc_number: 文号
        - publish_date: 发布日期
        - implement_date: 实施日期
        """
        try:
            response = self.session.get(url, timeout=10)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                return {}
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 提取全文
            content_div = soup.find('div', class_='content') or soup.find('div', id='content') or soup.find('article')
            full_text = content_div.get_text(strip=True) if content_div else ""
            
            # 从全文中提取文号和日期
            doc_number = self.extract_doc_number(full_text)
            publish_date = self.extract_date(full_text)
            
            return {
                'full_text': full_text[:5000],  # 限制长度
                'doc_number': doc_number,
                'publish_date': publish_date,
                'implement_date': ""  # 需要进一步解析
            }
            
        except Exception as e:
            logging.error(f"爬取详情页失败 {url}: {e}")
            return {}
    
    def crawl_category(self, category_name: str, url: str, max_items: int = 1000, fetch_detail: bool = False) -> List[Dict]:
        """
        爬取指定分类的政策（支持翻页，爬取所有页面）
        
        Args:
            category_name: 分类名称
            url: 分类URL
            max_items: 最大爬取数量（默认1000，足够爬完所有页）
            fetch_detail: 是否爬取详情页（耗时较长）
        """
        policies = []
        page = 1
        consecutive_empty_pages = 0  # 连续空页计数
        
        logging.info(f"开始爬取【{category_name}】，爬取所有页面")
        
        while consecutive_empty_pages < 3:  # 连续3页无数据则停止
            try:
                # 构建分页URL
                if page == 1:
                    page_url = url
                else:
                    # 河北省网站分页格式：index.html -> list-2.html, list-3.html
                    page_url = url.replace('index.html', f'list-{page}.html')
                
                logging.info(f"  爬取第 {page} 页: {page_url}")
                
                response = self.session.get(page_url, timeout=10)
                response.encoding = 'utf-8'
                
                if response.status_code != 200:
                    logging.warning(f"  第 {page} 页请求失败: {response.status_code}")
                    consecutive_empty_pages += 1
                    page += 1
                    continue
                
                soup = BeautifulSoup(response.text, 'html.parser')
                all_links = soup.find_all('a', href=True)
                
                page_policies = 0  # 本页爬取数量
                page_policies = 0  # 本页爬取数量
                
                for link in all_links:
                    try:
                        text = link.get_text(strip=True)
                        href = link.get('href', '')
                        
                        if not text or len(text) < 10:
                            continue
                        
                        if href.startswith('javascript') or not href:
                            continue
                        
                        # 过滤掉ICP备案等无关链接
                        if 'ICP' in text or '公网安备' in text:
                            continue
                        
                        # 构建完整URL
                        if href.startswith('http'):
                            full_url = href
                        elif href.startswith('/'):
                            full_url = f"http://nync.hebei.gov.cn{href}"
                        else:
                            full_url = f"http://nync.hebei.gov.cn/{href}"
                        
                        # 避免重复
                        if any(p['source_url'] == full_url for p in policies):
                            continue
                        
                        # 基础信息
                        doc_number = self.extract_doc_number(text)
                        publish_date = self.extract_date(text)
                        
                        # 是否爬取详情页
                        detail_info = {}
                        if fetch_detail:
                            logging.info(f"  爬取详情: {text[:30]}...")
                            detail_info = self.crawl_policy_detail(full_url)
                            time.sleep(1)  # 延迟
                        
                        # 创建政策文件实体
                        policy = PolicyEntity.create_policy_document(
                            title=text,
                            url=full_url,
                            category=category_name,
                            doc_number=detail_info.get('doc_number') or doc_number,
                            publish_date=detail_info.get('publish_date') or publish_date,
                            implement_date=detail_info.get('implement_date', ''),
                            full_text=detail_info.get('full_text', ''),
                            source_url=full_url
                        )
                        
                        policies.append(policy)
                        page_policies += 1
                        
                        if not fetch_detail:  # 只在不爬详情时显示进度
                            if len(policies) % 10 == 0:
                                logging.info(f"  已爬取 {len(policies)} 条")
                        else:
                            logging.info(f"  [{len(policies)}] {text[:50]}...")
                    
                    except Exception as e:
                        logging.error(f"解析链接失败: {e}")
                        continue
                
                # 如果本页有新数据，重置计数器
                if page_policies > 0:
                    consecutive_empty_pages = 0
                    logging.info(f"  第 {page} 页爬取 {page_policies} 条，累计 {len(policies)} 条")
                else:
                    consecutive_empty_pages += 1
                    logging.info(f"  第 {page} 页无新数据")
                
                page += 1
                time.sleep(0.5)  # 翻页延迟
                
            except Exception as e:
                logging.error(f"爬取第 {page} 页失败: {e}")
                consecutive_empty_pages += 1
                page += 1
                continue
        
        logging.info(f"【{category_name}】爬取完成，共 {len(policies)} 条（共 {page-1} 页）")
        return policies
    
    def crawl_all(self, max_items_per_category: int = 100, fetch_detail: bool = False) -> List[Dict]:
        """
        爬取所有分类的政策
        
        Args:
            max_items_per_category: 每个分类最大爬取数量
            fetch_detail: 是否爬取详情页
        """
        all_policies = []
        
        for category_name, url in self.SOURCES.items():
            policies = self.crawl_category(category_name, url, max_items_per_category, fetch_detail)
            all_policies.extend(policies)
            time.sleep(1)
        
        return all_policies
    
    def save_to_json(self, policies: List[Dict], filename: str):
        """保存到JSON文件"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(policies, f, ensure_ascii=False, indent=2)
            logging.info(f"数据已保存到: {filename}")
        except Exception as e:
            logging.error(f"保存文件失败: {e}")


def main():
    """主函数"""
    print("=" * 60)
    print("河北省农业政策知识图谱爬虫 - 专业版")
    print("面向农业政策文献的知识图谱构建与智能问答研究")
    print("=" * 60)
    print()
    
    print("数据字段设计：")
    print("  核心实体: PolicyDocument（政策文件）")
    print("  关键属性: doc_id, title, doc_number, publish_date,")
    print("           implement_date, status, issuing_org, region,")
    print("           category, full_text, source_url")
    print()
    
    print("数据源（5个分类）：")
    for i, name in enumerate(HebeiPolicyCrawler.SOURCES.keys(), 1):
        print(f"  {i}. {name}")
    print()
    
    print("爬取模式：")
    print("  1. 快速模式（不爬详情页，约5-10分钟）")
    print("  2. 完整模式（爬取详情页含全文，约30-60分钟）")
    print()
    print("说明：两种模式都会爬取所有页面，直到最后一页")
    print()
    
    mode = input("请选择模式 (1/2): ").strip()
    
    if mode == '1':
        fetch_detail = False
        output_file = 'data/hebei_policies_all.json'
        print("\n已选择：快速模式（不爬详情页）")
    elif mode == '2':
        fetch_detail = True
        output_file = 'data/hebei_policies_all_full.json'
        print("\n已选择：完整模式（含全文）")
    else:
        print("无效选项")
        return
    
    print()
    print("=" * 60)
    print("开始爬取...")
    print("=" * 60)
    print()
    
    crawler = HebeiPolicyCrawler()
    policies = crawler.crawl_all(max_items_per_category=1000, fetch_detail=fetch_detail)
    
    if policies:
        crawler.save_to_json(policies, output_file)
        
        print()
        print("=" * 60)
        print("爬取完成")
        print("=" * 60)
        print(f"总计: {len(policies)} 条政策")
        print()
        
        # 统计
        categories = {}
        has_doc_number = 0
        has_date = 0
        has_full_text = 0
        
        for policy in policies:
            cat = policy.get('category', '未知')
            categories[cat] = categories.get(cat, 0) + 1
            if policy.get('doc_number'):
                has_doc_number += 1
            if policy.get('publish_date'):
                has_date += 1
            if policy.get('full_text'):
                has_full_text += 1
        
        print("按分类统计：")
        for cat, count in categories.items():
            print(f"  - {cat}: {count} 条")
        
        print()
        print("数据质量：")
        print(f"  - 包含文号: {has_doc_number} 条 ({has_doc_number/len(policies)*100:.1f}%)")
        print(f"  - 包含日期: {has_date} 条 ({has_date/len(policies)*100:.1f}%)")
        if fetch_detail:
            print(f"  - 包含全文: {has_full_text} 条 ({has_full_text/len(policies)*100:.1f}%)")
        
        print()
        print(f"数据文件: {output_file}")
        print()
    else:
        print("未爬取到任何数据")


if __name__ == '__main__':
    main()

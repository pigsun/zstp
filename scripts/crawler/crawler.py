"""
农业政策爬虫 - 从官网爬取结构化数据

支持的数据源：
1. 农业农村部官网
2. 中国政府网1
3. 各省农业农村厅官网
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import logging
from datetime import datetime
from typing import List, Dict
import re

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


class AgriculturePolicyCrawler:
    """农业政策爬虫"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def crawl_hebei_policies(self, max_items: int = 50) -> List[Dict]:
        """
        爬取河北省农业农村厅政策文件
        
        Args:
            max_items: 最大爬取条数
            
        Returns:
            政策列表
        """
        policies = []
        base_url = "http://nync.hebei.gov.cn"
        
        logging.info(f"开始爬取河北省农业农村厅政策文件，最多 {max_items} 条")
        
        try:
            # 获取主页
            logging.info(f"访问主页: {base_url}")
            response = self.session.get(base_url, timeout=10)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                logging.error(f"主页请求失败: {response.status_code}")
                return policies
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 查找所有链接
            all_links = soup.find_all('a', href=True)
            
            # 过滤政策相关链接
            policy_keywords = ['通知', '公告', '政策', '法规', '文件', '解读']
            
            for link in all_links:
                if len(policies) >= max_items:
                    break
                
                try:
                    text = link.get_text(strip=True)
                    href = link.get('href', '')
                    
                    # 检查是否包含政策关键词且标题长度合适
                    if not any(keyword in text for keyword in policy_keywords):
                        continue
                    
                    if not text or len(text) < 10:
                        continue
                    
                    # 跳过非内容链接
                    if href.startswith('javascript') or not href:
                        continue
                    
                    # 构建完整URL
                    if href.startswith('http'):
                        full_url = href
                    elif href.startswith('/'):
                        full_url = f"{base_url}{href}"
                    else:
                        full_url = f"{base_url}/{href}"
                    
                    # 提取日期（从URL或文本中）
                    date = ''
                    date_match = re.search(r'(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})', text)
                    if date_match:
                        date = f"{date_match.group(1)}-{date_match.group(2).zfill(2)}-{date_match.group(3).zfill(2)}"
                    
                    # 判断类型
                    policy_type = '政策文件'
                    if '通知' in text or '公告' in text:
                        policy_type = '通知公告'
                    elif '解读' in text:
                        policy_type = '政策解读'
                    elif '法规' in text:
                        policy_type = '法律法规'
                    
                    policy = {
                        'title': text,
                        'url': full_url,
                        'date': date,
                        'source': '河北省农业农村厅',
                        'type': policy_type
                    }
                    
                    # 避免重复
                    if not any(p['url'] == full_url for p in policies):
                        policies.append(policy)
                        logging.info(f"  提取政策 ({len(policies)}/{max_items}): {text[:50]}...")
                    
                except Exception as e:
                    logging.error(f"解析链接失败: {e}")
                    continue
            
        except Exception as e:
            logging.error(f"爬取失败: {e}")
        
        logging.info(f"共爬取 {len(policies)} 条政策")
        return policies
    
    def crawl_moa_policies(self, max_pages: int = 5) -> List[Dict]:
        """
        爬取农业农村部政策文件
        
        Args:
            max_pages: 最大爬取页数
            
        Returns:
            政策列表
        """
        policies = []
        base_url = "http://www.moa.gov.cn/gk/zcfg/"
        
        logging.info(f"开始爬取农业农村部政策文件，最多 {max_pages} 页")
        
        for page in range(1, max_pages + 1):
            try:
                url = f"{base_url}index_{page}.htm" if page > 1 else f"{base_url}index.htm"
                logging.info(f"爬取第 {page} 页: {url}")
                
                response = self.session.get(url, timeout=10)
                response.encoding = 'utf-8'
                
                if response.status_code != 200:
                    logging.warning(f"页面请求失败: {response.status_code}")
                    continue
                
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 查找政策列表（需要根据实际网页结构调整）
                policy_items = soup.find_all('li', class_='list_item')
                
                for item in policy_items:
                    try:
                        # 提取标题和链接
                        title_tag = item.find('a')
                        if not title_tag:
                            continue
                        
                        title = title_tag.get_text(strip=True)
                        link = title_tag.get('href', '')
                        
                        # 提取日期
                        date_tag = item.find('span', class_='date')
                        date = date_tag.get_text(strip=True) if date_tag else ''
                        
                        # 构建完整URL
                        if link and not link.startswith('http'):
                            link = f"http://www.moa.gov.cn{link}"
                        
                        policy = {
                            'title': title,
                            'url': link,
                            'date': date,
                            'source': '农业农村部',
                            'type': '政策文件'
                        }
                        
                        policies.append(policy)
                        logging.info(f"  提取政策: {title}")
                        
                    except Exception as e:
                        logging.error(f"解析政策项失败: {e}")
                        continue
                
                # 延迟，避免请求过快
                time.sleep(1)
                
            except Exception as e:
                logging.error(f"爬取第 {page} 页失败: {e}")
                continue
        
        logging.info(f"共爬取 {len(policies)} 条政策")
        return policies
    
    def crawl_policy_detail(self, url: str) -> Dict:
        """
        爬取政策详情页
        
        Args:
            url: 政策详情页URL
            
        Returns:
            政策详情
        """
        try:
            logging.info(f"爬取政策详情: {url}")
            
            response = self.session.get(url, timeout=10)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                return {}
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 提取详细信息（需要根据实际网页结构调整）
            detail = {
                'url': url,
                'title': '',
                'publish_org': '',
                'publish_date': '',
                'doc_number': '',
                'content': ''
            }
            
            # 提取标题
            title_tag = soup.find('h1') or soup.find('div', class_='title')
            if title_tag:
                detail['title'] = title_tag.get_text(strip=True)
            
            # 提取发文机关、文号、日期等
            info_div = soup.find('div', class_='info') or soup.find('div', class_='source')
            if info_div:
                info_text = info_div.get_text()
                
                # 提取发文机关
                org_match = re.search(r'发文机关[：:]\s*([^\s]+)', info_text)
                if org_match:
                    detail['publish_org'] = org_match.group(1)
                
                # 提取文号
                doc_match = re.search(r'文\s*号[：:]\s*([^\s]+)', info_text)
                if doc_match:
                    detail['doc_number'] = doc_match.group(1)
                
                # 提取日期
                date_match = re.search(r'(\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?)', info_text)
                if date_match:
                    detail['publish_date'] = date_match.group(1)
            
            # 提取正文内容
            content_div = soup.find('div', class_='content') or soup.find('div', id='content')
            if content_div:
                detail['content'] = content_div.get_text(strip=True)
            
            return detail
            
        except Exception as e:
            logging.error(f"爬取详情页失败: {e}")
            return {}
    
    def save_to_json(self, policies: List[Dict], filename: str):
        """
        保存到JSON文件
        
        Args:
            policies: 政策列表
            filename: 文件名
        """
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(policies, f, ensure_ascii=False, indent=2)
            logging.info(f"数据已保存到: {filename}")
        except Exception as e:
            logging.error(f"保存文件失败: {e}")


def main():
    """主函数"""
    print("=" * 60)
    print("农业政策爬虫")
    print("=" * 60)
    print()
    print("请选择爬取目标：")
    print("1. 河北省农业农村厅")
    print("2. 农业农村部")
    print()
    
    choice = input("请输入选项 (1/2): ").strip()
    
    crawler = AgriculturePolicyCrawler()
    policies = []
    
    if choice == '1':
        # 爬取河北省农业农村厅
        print("\n开始爬取河北省农业农村厅...")
        policies = crawler.crawl_hebei_policies(max_items=50)
        output_prefix = 'hebei'
    elif choice == '2':
        # 爬取农业农村部
        print("\n开始爬取农业农村部...")
        policies = crawler.crawl_moa_policies(max_pages=3)
        output_prefix = 'moa'
    else:
        print("无效选项！")
        return
    
    if not policies:
        print("未爬取到任何政策")
        return
    
    # 保存列表
    list_filename = f'data/{output_prefix}_policies_list.json'
    crawler.save_to_json(policies, list_filename)
    
    # 询问是否爬取详情
    print(f"\n共爬取到 {len(policies)} 条政策")
    detail_choice = input("是否爬取详情页？(y/n): ")
    
    if detail_choice.lower() == 'y':
        detailed_policies = []
        max_details = min(10, len(policies))
        
        for i, policy in enumerate(policies[:max_details], 1):
            print(f"\n爬取详情 {i}/{max_details}: {policy['title']}")
            detail = crawler.crawl_policy_detail(policy['url'])
            
            if detail:
                policy.update(detail)
                detailed_policies.append(policy)
            
            time.sleep(2)  # 延迟2秒
        
        # 保存详情
        detail_filename = f'data/{output_prefix}_policies_detailed.json'
        crawler.save_to_json(detailed_policies, detail_filename)
        print(f"\n详情已保存，共 {len(detailed_policies)} 条")
    
    print("\n" + "=" * 60)
    print("爬取完成！")
    print("=" * 60)


if __name__ == '__main__':
    main()


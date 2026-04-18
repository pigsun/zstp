import time
import json
import csv
import random
import logging
from urllib.parse import urljoin
from typing import List, Dict, Optional

import requests
from bs4 import BeautifulSoup


# =========================
# 1) 基础配置（按目标网站修改）
# =========================
BASE_URL = "https://example.com/news"
PAGE_URL_TEMPLATE = "https://example.com/news?page={page}"  # 分页URL模板
MAX_PAGES = 3
REQUEST_TIMEOUT = 10
SLEEP_RANGE = (0.5, 1.2)

# CSS选择器（按网页结构修改）
LIST_ITEM_SELECTOR = ".news-item"
TITLE_SELECTOR = ".title"
LINK_SELECTOR = "a"
DATE_SELECTOR = ".date"

# 输出文件
OUTPUT_JSON = "crawl_result.json"
OUTPUT_CSV = "crawl_result.csv"


# =========================
# 2) 日志配置
# =========================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# =========================
# 3) 请求函数（带重试）
# =========================
def fetch_html(url: str, retries: int = 2) -> Optional[str]:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
    }

    for attempt in range(retries + 1):
        try:
            resp = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            resp.encoding = resp.apparent_encoding
            return resp.text
        except Exception as e:
            logging.warning(f"请求失败: {url}, attempt={attempt + 1}, err={e}")
            if attempt < retries:
                time.sleep(1.0)
            else:
                return None


# =========================
# 4) 解析函数（按站点结构改）
# =========================
def parse_list_page(html: str, page_url: str) -> List[Dict]:
    soup = BeautifulSoup(html, "html.parser")
    items = soup.select(LIST_ITEM_SELECTOR)

    results = []
    for item in items:
        try:
            title_tag = item.select_one(TITLE_SELECTOR)
            link_tag = item.select_one(LINK_SELECTOR)
            date_tag = item.select_one(DATE_SELECTOR)

            title = title_tag.get_text(strip=True) if title_tag else ""
            href = link_tag.get("href", "").strip() if link_tag else ""
            url = urljoin(page_url, href) if href else ""
            publish_date = date_tag.get_text(strip=True) if date_tag else ""

            # 空值过滤
            if not title or not url:
                continue

            results.append({
                "title": title,
                "url": url,
                "publish_date": publish_date,
                "source_page": page_url,
            })
        except Exception as e:
            logging.debug(f"解析单条失败: {e}")
            continue

    return results


# =========================
# 5) 去重函数
# =========================
def deduplicate(records: List[Dict]) -> List[Dict]:
    seen = set()
    uniq = []
    for r in records:
        key = r.get("url", "").strip()  # 常用URL去重
        if not key:
            continue
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)
    return uniq


# =========================
# 6) 保存函数
# =========================
def save_json(records: List[Dict], filename: str):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    logging.info(f"JSON已保存: {filename}")


def save_csv(records: List[Dict], filename: str):
    if not records:
        logging.info("无数据，跳过CSV保存")
        return

    fieldnames = list(records[0].keys())
    with open(filename, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)
    logging.info(f"CSV已保存: {filename}")


# =========================
# 7) 主流程
# =========================
def crawl():
    all_records = []
    failed_pages = 0

    for page in range(1, MAX_PAGES + 1):
        page_url = BASE_URL if page == 1 else PAGE_URL_TEMPLATE.format(page=page)
        logging.info(f"正在抓取第{page}页: {page_url}")

        html = fetch_html(page_url)
        if not html:
            failed_pages += 1
            continue

        page_records = parse_list_page(html, page_url)
        logging.info(f"第{page}页提取到 {len(page_records)} 条")
        all_records.extend(page_records)

        time.sleep(random.uniform(*SLEEP_RANGE))

    before = len(all_records)
    all_records = deduplicate(all_records)
    after = len(all_records)

    logging.info(
        f"抓取完成: 原始{before}条, 去重后{after}条, 失败页数{failed_pages}"
    )

    save_json(all_records, OUTPUT_JSON)
    save_csv(all_records, OUTPUT_CSV)


if __name__ == "__main__":
    crawl()


import requests

urls = {
    '政策文件': 'https://nync.hebei.gov.cn/html/www/xxgkzl/zhengcfg/list-2.html',
    '政策解读': 'https://nync.hebei.gov.cn/html/www/indexzcjd/list-2.html',
    '规范性文件': 'https://nync.hebei.gov.cn/html/www/xxgkzl/guifxwj/list-2.html',
    '其他文件': 'https://nync.hebei.gov.cn/html/www/xxgkzl/tgfxwj/list-2.html'
}

for name, url in urls.items():
    try:
        r = requests.get(url, timeout=5)
        print(f'{name}: {r.status_code}')
    except Exception as e:
        print(f'{name}: Error - {e}')


"""
文件处理工具函数
"""
import os
from pathlib import Path
from typing import List


def get_all_files(directory: str, extensions: List[str] = None) -> List[str]:
    """
    获取目录下所有指定扩展名的文件
    
    Args:
        directory: 目录路径
        extensions: 文件扩展名列表，如 ['.pdf', '.docx']
        
    Returns:
        文件路径列表
    """
    directory = Path(directory)
    
    if not directory.exists():
        return []
    
    files = []
    
    for file_path in directory.rglob('*'):
        if file_path.is_file():
            if extensions is None or file_path.suffix.lower() in extensions:
                files.append(str(file_path))
    
    return files


def ensure_dir(directory: str) -> None:
    """
    确保目录存在，不存在则创建
    
    Args:
        directory: 目录路径
    """
    Path(directory).mkdir(parents=True, exist_ok=True)


def get_file_size(file_path: str) -> int:
    """
    获取文件大小（字节）
    
    Args:
        file_path: 文件路径
        
    Returns:
        文件大小
    """
    return os.path.getsize(file_path)


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小
    
    Args:
        size_bytes: 文件大小（字节）
        
    Returns:
        格式化后的文件大小字符串
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"


def read_file(file_path: str, encoding: str = 'utf-8') -> str:
    """
    读取文件内容
    
    Args:
        file_path: 文件路径
        encoding: 文件编码
        
    Returns:
        文件内容
    """
    try:
        with open(file_path, 'r', encoding=encoding) as f:
            return f.read()
    except UnicodeDecodeError:
        # 尝试其他编码
        try:
            with open(file_path, 'r', encoding='gbk') as f:
                return f.read()
        except:
            return ""


def write_file(file_path: str, content: str, encoding: str = 'utf-8') -> None:
    """
    写入文件内容
    
    Args:
        file_path: 文件路径
        content: 文件内容
        encoding: 文件编码
    """
    # 确保目录存在
    ensure_dir(os.path.dirname(file_path))
    
    with open(file_path, 'w', encoding=encoding) as f:
        f.write(content)


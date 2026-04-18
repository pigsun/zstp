"""
文档解析器 - 支持PDF、DOC、DOCX、WPS等格式
"""
import os
import re
from pathlib import Path
from typing import Dict, Optional

import PyPDF2
import pdfplumber
from docx import Document


class DocumentParser:
    """文档解析器类"""
    
    def __init__(self):
        """初始化文档解析器"""
        self.supported_formats = ['.pdf', '.doc', '.docx', '.wps']
    
    def parse(self, file_path: str) -> Optional[Dict[str, str]]:
        """
        解析文档
        
        Args:
            file_path: 文档路径
            
        Returns:
            包含文档内容和元数据的字典
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            print(f"文件不存在: {file_path}")
            return None
        
        ext = file_path.suffix.lower()
        
        if ext not in self.supported_formats:
            print(f"不支持的文件格式: {ext}")
            return None
        
        try:
            if ext == '.pdf':
                return self._parse_pdf(file_path)
            elif ext in ['.doc', '.docx', '.wps']:
                return self._parse_word(file_path)
        except Exception as e:
            print(f"解析文件失败 {file_path}: {str(e)}")
            return None
    
    def _parse_pdf(self, file_path: Path) -> Dict[str, str]:
        """
        解析PDF文档
        
        Args:
            file_path: PDF文件路径
            
        Returns:
            文档内容字典
        """
        text = ""
        metadata = {}
        
        # 尝试使用pdfplumber解析（更准确）
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                
                # 获取元数据
                if pdf.metadata:
                    metadata = {
                        'title': pdf.metadata.get('Title', ''),
                        'author': pdf.metadata.get('Author', ''),
                        'subject': pdf.metadata.get('Subject', ''),
                        'creator': pdf.metadata.get('Creator', ''),
                    }
        except Exception as e:
            print(f"pdfplumber解析失败，尝试PyPDF2: {str(e)}")
            
            # 备用方案：使用PyPDF2
            try:
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    
                    for page in pdf_reader.pages:
                        text += page.extract_text() + "\n"
                    
                    # 获取元数据
                    if pdf_reader.metadata:
                        metadata = {
                            'title': pdf_reader.metadata.get('/Title', ''),
                            'author': pdf_reader.metadata.get('/Author', ''),
                            'subject': pdf_reader.metadata.get('/Subject', ''),
                            'creator': pdf_reader.metadata.get('/Creator', ''),
                        }
            except Exception as e2:
                print(f"PyPDF2解析也失败: {str(e2)}")
                text = ""
        
        return {
            'filename': file_path.name,
            'filepath': str(file_path),
            'content': self._clean_text(text),
            'metadata': metadata,
            'format': 'pdf'
        }
    
    def _parse_word(self, file_path: Path) -> Dict[str, str]:
        """
        解析Word文档（DOC、DOCX、WPS）
        
        Args:
            file_path: Word文件路径
            
        Returns:
            文档内容字典
        """
        text = ""
        metadata = {}
        
        try:
            # python-docx可以处理docx和部分wps文件
            doc = Document(file_path)
            
            # 提取段落文本
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            # 提取表格文本
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + " "
                    text += "\n"
            
            # 获取文档属性
            core_properties = doc.core_properties
            metadata = {
                'title': core_properties.title or '',
                'author': core_properties.author or '',
                'subject': core_properties.subject or '',
                'keywords': core_properties.keywords or '',
            }
            
        except Exception as e:
            print(f"Word文档解析失败: {str(e)}")
            # 对于.doc文件，可能需要其他库如win32com（仅Windows）
            # 这里简单返回空内容
            text = ""
        
        return {
            'filename': file_path.name,
            'filepath': str(file_path),
            'content': self._clean_text(text),
            'metadata': metadata,
            'format': file_path.suffix.lower()[1:]
        }
    
    def _clean_text(self, text: str) -> str:
        """
        清理文本
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        if not text:
            return ""
        
        # 移除多余的空白字符
        text = re.sub(r'\s+', ' ', text)
        
        # 移除特殊字符（保留中文、英文、数字、常用标点）
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s，。！？、；：""''（）《》【】\-\.\,\!\?\:\;\(\)\[\]]', '', text)
        
        # 移除多余的空行
        text = re.sub(r'\n\s*\n', '\n', text)
        
        return text.strip()
    
    def batch_parse(self, directory: str) -> list:
        """
        批量解析目录下的所有文档
        
        Args:
            directory: 文档目录路径
            
        Returns:
            解析结果列表
        """
        directory = Path(directory)
        results = []
        
        if not directory.exists():
            print(f"目录不存在: {directory}")
            return results
        
        # 遍历目录下的所有文件
        for file_path in directory.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in self.supported_formats:
                print(f"正在解析: {file_path.name}")
                result = self.parse(str(file_path))
                if result and result['content']:
                    results.append(result)
                    print(f"  ✓ 成功解析，内容长度: {len(result['content'])} 字符")
                else:
                    print(f"  ✗ 解析失败或内容为空")
        
        print(f"\n总计解析 {len(results)}/{len(list(directory.iterdir()))} 个文档")
        return results


if __name__ == "__main__":
    # 测试代码
    parser = DocumentParser()
    
    # 测试单个文件
    test_file = "data/1629946552967.pdf"
    if os.path.exists(test_file):
        result = parser.parse(test_file)
        if result:
            print(f"文件名: {result['filename']}")
            print(f"格式: {result['format']}")
            print(f"内容预览: {result['content'][:200]}...")
    
    # 测试批量解析
    # results = parser.batch_parse("data")
    # print(f"成功解析 {len(results)} 个文档")


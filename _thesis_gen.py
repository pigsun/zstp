# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

doc = Document()
sec = doc.sections[0]
sec.left_margin = Cm(3)
sec.right_margin = Cm(2.5)
sec.top_margin = Cm(2.5)
sec.bottom_margin = Cm(2.5)

OUT = 'c:/Users/20916/PycharmProjects/Knowledge_Graph2/thesis_modified.docx'

def ef(run, name='Song', size=12, bold=False):
    cn = {'Song': '\u5b8b\u4f53', 'Hei': '\u9ed1\u4f53', 'Kai': '\u6977\u4f53'}.get(name, name)
    run.font.name = cn
    try:
        run._element.rPr.rFonts.set(qn('w:eastAsia'), cn)
    except Exception:
        pass
    run.font.size = Pt(size)
    run.font.bold = bold

def H(text, level=1):
    p = doc.add_heading(text, level)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    sz = {1: 16, 2: 14, 3: 13}.get(level, 12)
    for r in p.runs:
        ef(r, 'Hei', sz, True)
    return p

def P(text, indent=True, bold=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        p.paragraph_format.first_line_indent = Pt(24)
    r = p.add_run(text)
    ef(r, 'Song', 12, bold)
    return p

def BL(text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Pt(24)
    r = p.add_run(text)
    ef(r, 'Song', 12)
    return p

def center(text, size=12, bold=False, name='Song'):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    ef(r, name, size, bold)
    return p

# ===================== 封面 =====================
center('\u6cb3\u5317\u519c\u4e1a\u5927\u5b66\u672c\u79d1\u6bd5\u4e1a\u8bbe\u8ba1\u8bf4\u660e\u4e66', 18, True, 'Hei')
doc.add_paragraph()
center('\u5b66\u58eb\u5b66\u4f4d\u8bba\u6587\uff08\u8bbe\u8ba1\uff09', 16, True, 'Hei')
doc.add_paragraph()
doc.add_paragraph()
center('\u9898\u76ee\uff1a\u9762\u5411\u519c\u4e1a\u653f\u7b56\u6587\u732e\u7684\u77e5\u8bc6\u56fe\u8c31\u6784\u5efa\u4e0e\u667a\u80fd\u95ee\u7b54\u7814\u7a76', 14, True)
doc.add_paragraph()
for label, val in [('\u59d3  \u540d', '[\u5b66\u751f\u59d3\u540d]'), ('\u5b66  \u53f7', '[\u5b66\u53f7]'), ('\u9662  \u7cfb', '\u4fe1\u606f\u79d1\u5b66\u4e0e\u6280\u672f\u5b66\u9662'), ('\u4e13  \u4e1a', '\u6570\u636e\u79d1\u5b66\u4e0e\u5927\u6570\u636e\u6280\u672f'), ('\u6307\u5bfc\u6559\u5e08', '[\u6307\u5bfc\u6559\u5e08\u59d3\u540d]')]:
    center(f'{label}\uff1a{val}', 13)
doc.add_paragraph()
center('2025 \u5e74 5 \u6708 29 \u65e5', 13)
doc.add_page_break()

# ===================== 摘要 =====================
H('\u6458  \u8981', 1)
P('\u968f\u7740\u519c\u4e1a\u6570\u5b57\u5316\u8fdb\u7a0b\u7684\u52a0\u901f\uff0c\u519c\u4e1a\u653f\u7b56\u6587\u732e\u6570\u91cf\u5e9e\u5927\u4e14\u591a\u4e3a\u975e\u7ed3\u6784\u5316\u6587\u672c\uff0c\u5bfc\u81f4\u653f\u7b56\u4fe1\u606f\u96be\u4ee5\u9ad8\u6548\u83b7\u53d6\u548c\u6df1\u5ea6\u5229\u7528\u3002\u672c\u7814\u7a76\u9762\u5411\u6cb3\u5317\u7701\u519c\u4e1a\u653f\u7b56\u6587\u732e\uff0c\u6784\u5efa\u4e86\u57fa\u4e8e\u77e5\u8bc6\u56fe\u8c31\u7684\u667a\u80fd\u95ee\u7b54\u7cfb\u7edf\uff0c\u4ee5\u63d0\u5347\u519c\u4e1a\u653f\u7b56\u4fe1\u606f\u7684\u667a\u80fd\u5316\u670d\u52a1\u6c34\u5e73\u3002\u7814\u7a76\u5185\u5bb9\u5305\u62ec\uff1a\u8bbe\u8ba1\u5e76\u5b9e\u73b0\u9762\u5411\u6cb3\u5317\u7701\u519c\u4e1a\u519c\u6751\u5385\u5b98\u7f51\u7684\u5b9a\u5411\u7f51\u7edc\u722c\u866b\uff0c\u81ea\u52a8\u91c7\u96c6\u7ed3\u6784\u5316\u653f\u7b56\u6570\u636e\uff1b\u901a\u8fc7\u57fa\u4e8e\u89c4\u5219\u4e0e\u8bcd\u6027\u6807\u6ce8\u76f8\u7ed3\u5408\u7684\u65b9\u6cd5\u4ece\u653f\u7b56\u6587\u672c\u4e2d\u62bd\u53d6\u5b9e\u4f53\u4e0e\u5173\u7cfb\uff0c\u6784\u5efa\u519c\u4e1a\u653f\u7b56\u672c\u4f53\u6a21\u578b\uff1b\u5229\u7528Neo4j\u56fe\u6570\u636e\u5e93\u8fdb\u884c\u77e5\u8bc6\u5b58\u50a8\u4e0e\u67e5\u8be2\uff1b\u57fa\u4e8e\u6784\u5efa\u7684\u77e5\u8bc6\u56fe\u8c31\u8bbe\u8ba1\u5e76\u5b9e\u73b0\u652f\u6301\u591a\u79cd\u610f\u56fe\u8bc6\u522b\u6a21\u5f0f\u7684\u667a\u80fd\u95ee\u7b54\u7cfb\u7edf\uff0c\u80fd\u591f\u7406\u89e3\u7528\u6237\u81ea\u7136\u8bed\u8a00\u67e5\u8be2\u5e76\u8fd4\u56de\u7cbe\u51c6\u7b54\u6848\uff1b\u540c\u65f6\u8f7b\u5ea6\u96c6\u6210DeepSeek\u5927\u8bed\u8a00\u6a21\u578b\uff0c\u5bf9\u68c0\u7d22\u7ed3\u679c\u8fdb\u884c\u667a\u80fd\u6c47\u603b\u4e0e\u6df1\u5ea6\u89e3\u8bfb\uff0c\u5b9e\u73b0\u4ece\u201c\u4fe1\u606f\u68c0\u7d22\u201d\u5230\u201c\u667a\u80fd\u5206\u6790\u201d\u7684\u80fd\u529b\u8dc3\u5347\u3002\u7cfb\u7edf\u4ee5Flask Web\u6846\u67b6\u63d0\u4f9b\u670d\u52a1\uff0c\u524d\u7aef\u652f\u6301Markdown\u6e32\u67d3\u4e0e\u5b9e\u65f6\u5bf9\u8bdd\u4ea4\u4e92\u3002\u6700\u7ec8\u6784\u5efa\u4e86\u5305\u542b831\u6761\u653f\u7b56\u6587\u4ef6\u30011015\u4e2a\u77e5\u8bc6\u8282\u70b9\u30012729\u6761\u5173\u7cfb\u7684\u6cb3\u5317\u7701\u519c\u4e1a\u653f\u7b56\u77e5\u8bc6\u56fe\u8c31\uff0c\u667a\u80fd\u95ee\u7b54\u7cfb\u7edf\u5728\u591a\u7c7b\u653f\u7b56\u67e5\u8be2\u4efb\u52a1\u4e2d\u8868\u73b0\u826f\u597d\u3002')
p = doc.add_paragraph()
r = p.add_run('\u5173\u952e\u8bcd\uff1a'); ef(r, 'Song', 12, True)
r2 = p.add_run('\u519c\u4e1a\u653f\u7b56\uff1b\u77e5\u8bc6\u56fe\u8c31\uff1b\u81ea\u7136\u8bed\u8a00\u5904\u7406\uff1b\u667a\u80fd\u95ee\u7b54\uff1bDeepSeek\uff1bNeo4j'); ef(r2, 'Song', 12)
doc.add_page_break()

# ===================== Abstract =====================
H('Abstract', 1)
P('With the acceleration of agricultural digitalization, the vast and largely unstructured nature of agricultural policy documents poses significant challenges to efficient information retrieval and in-depth utilization. This study focuses on agricultural policy documents from Hebei Province and constructs an intelligent question-answering (QA) system based on a knowledge graph, aiming to enhance the intelligent service level of agricultural policy information. The research encompasses: designing and implementing a targeted web crawler for the official website of the Hebei Provincial Department of Agriculture and Rural Affairs to automatically collect structured policy data; extracting entities and relations from policy texts using a combination of rule-based methods and part-of-speech tagging, and constructing an agricultural policy ontology model; storing and querying knowledge in a Neo4j graph database; designing and implementing a multi-intent QA system capable of understanding natural language queries and returning precise answers; and 

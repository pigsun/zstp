"""
DeepSeek API 轻量封装
直接使用 requests 调用 DeepSeek HTTP API（兼容 Python 3.6+）
"""
import os
import logging
import json
from typing import List, Dict, Optional

try:
    import requests as _requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    logging.warning("requests 包未安装，DeepSeek 功能不可用")


class DeepSeekClient:
    """
    DeepSeek API 客户端（基于 requests，兼容 Python 3.6+）

    若未配置 API Key 或网络不可达，所有方法均返回 None，
    调用方需做好降级处理。
    """

    BASE_URL = "https://api.deepseek.com/v1/chat/completions"
    DEFAULT_MODEL = "deepseek-chat"

    def __init__(self, api_key=None, model=None):
        # type: (Optional[str], Optional[str]) -> None
        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY", "")
        self.model = model or os.getenv("DEEPSEEK_MODEL", self.DEFAULT_MODEL)
        self._session = None

        if not REQUESTS_AVAILABLE:
            logging.warning("DeepSeekClient: requests 包不可用")
            return

        if not self.api_key:
            logging.warning("DeepSeekClient: 未设置 DEEPSEEK_API_KEY，AI 增强功能已禁用")
            return

        self._session = _requests.Session()
        self._session.headers.update({
            "Authorization": "Bearer {}".format(self.api_key),
            "Content-Type": "application/json",
        })
        logging.info("DeepSeekClient 初始化成功，模型: {}".format(self.model))

    @property
    def available(self):
        # type: () -> bool
        """是否可用"""
        return self._session is not None

    def chat(self, messages, temperature=0.7, max_tokens=2048):
        # type: (List[Dict[str, str]], float, int) -> Optional[str]
        """
        发送多轮对话请求。

        :param messages: [{"role": "user", "content": "你好"}, ...]
        :param temperature: 生成温度
        :param max_tokens: 最大输出 token
        :return: 模型回复文本，失败返回 None
        """
        if not self.available:
            return None
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        try:
            resp = self._session.post(
                self.BASE_URL,
                data=json.dumps(payload),
                timeout=60,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            logging.error("DeepSeek chat 调用失败: {}".format(e))
            return None

    def ask(self, user_prompt, system_prompt=None, temperature=0.7, max_tokens=2048):
        # type: (str, Optional[str], float, int) -> Optional[str]
        """
        单轮问答快捷方法。
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_prompt})
        return self.chat(messages, temperature=temperature, max_tokens=max_tokens)

    def summarize_policies(self, policies, question, max_policies=15):
        # type: (List[Dict], str, int) -> Optional[str]
        """
        让 DeepSeek 根据检索到的政策列表回答用户问题。

        :param policies: 从知识图谱检索到的政策字典列表
        :param question: 用户原始问题
        :param max_policies: 传入 AI 的最大政策条数
        :return: AI 生成的回答，失败返回 None
        """
        if not self.available or not policies:
            return None

        selected = policies[:max_policies]
        policy_texts = []
        for i, p in enumerate(selected, 1):
            title = p.get("name") or p.get("title", "未知标题")
            date = p.get("publish_date", "日期未知")
            category = p.get("category", "")
            url = p.get("url", "")
            summary = p.get("full_text", "")[:200] if p.get("full_text") else ""
            line = "{}. 【{}】{}（{}）".format(i, category, title, date)
            if summary:
                line += "\n   摘要：{}…".format(summary)
            if url:
                line += "\n   链接：{}".format(url)
            policy_texts.append(line)

        context = "\n".join(policy_texts)
        system_prompt = (
            "你是河北省农业政策智能助手，熟悉农业法规与政策。"
            "请根据下方检索到的政策文件，用简洁、专业的中文回答用户问题。"
            "回答要有条理，适当使用 Markdown 格式（加粗、列表等）。"
            "如果政策列表无法完全回答问题，请如实说明。"
        )
        user_prompt = (
            "用户问题：{}\n\n"
            "以下是从知识图谱中检索到的相关政策（共 {} 条）：\n\n"
            "{}\n\n"
            "请根据以上政策信息，给出详细、有参考价值的回答。"
        ).format(question, len(selected), context)

        return self.chat(
            [{"role": "system", "content": system_prompt},
             {"role": "user", "content": user_prompt}],
            temperature=0.5,
            max_tokens=2048,
        )

    def enhance_analysis(self, analysis_text, question):
        # type: (str, str) -> Optional[str]
        """
        让 DeepSeek 对已生成的政策分析报告进行深度解读与润色。

        :param analysis_text: 系统已生成的分析报告（Markdown）
        :param question: 用户原始问题
        :return: AI 深度解读文本，失败返回 None
        """
        if not self.available:
            return None

        system_prompt = (
            "你是资深的农业政策分析专家，擅长从政策文本中提炼规律和洞见。"
            "请在保留原有统计数据的基础上，对下方分析报告进行深度解读，"
            "提炼政策导向、重点变化和对农业从业者的实际影响，语言简洁专业。"
        )
        user_prompt = (
            "用户问题：{}\n\n"
            "系统初步分析结果：\n{}\n\n"
            "请基于以上内容，给出 2-3 段深度解读，重点说明：\n"
            "1. 政策整体导向与趋势\n"
            "2. 值得关注的重点变化\n"
            "3. 对农业生产者的实际建议"
        ).format(question, analysis_text)

        return self.chat(
            [{"role": "system", "content": system_prompt},
             {"role": "user", "content": user_prompt}],
            temperature=0.6,
            max_tokens=1024,
        )

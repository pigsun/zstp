"""
专家级农业政策知识图谱问答系统
- 查询理解：识别意图、时间、机构、地区、主题槽位
- 混合检索：图谱检索 + 文本检索 + 规则重排
- 证据回答：输出结论、证据、来源、推荐追问、可信度
- AI 增强：可选使用 DeepSeek 对结构化结果进行专家化总结
"""
import logging
import math
import random
import re
from collections import Counter, defaultdict
from datetime import datetime
from typing import Dict, List, Tuple

import jieba
import jieba.posseg as pseg

from src.ai.deepseek_client import DeepSeekClient
from src.kg.neo4j_connector import Neo4jConnector


class ImprovedQASystem:
    """专家级知识图谱问答系统"""

    def __init__(self, neo4j_uri: str, neo4j_user: str, neo4j_password: str):
        self.neo4j = Neo4jConnector(neo4j_uri, neo4j_user, neo4j_password)
        self.ai = DeepSeekClient()
        self.current_year = datetime.now().year

        self.stopwords = {
            '哪些', '什么', '怎么', '如何', '告诉', '介绍', '了解', '查询', '一下', '相关', '情况', '政策', '文件',
            '关于', '以及', '是否', '可以', '进行', '一个', '我们', '你们', '河北省', '农业', '农村', '工作'
        }
        self.synonyms = {
            '补贴': ['补助', '资助', '扶持', '奖励', '支持'],
            '粮食': ['小麦', '玉米', '大豆', '水稻'],
            '种植': ['栽培', '生产', '播种'],
            '养殖': ['饲养', '畜牧', '渔业'],
            '技术': ['科技', '创新', '数字化', '智能'],
            '乡村振兴': ['乡村建设', '和美乡村', '乡村发展'],
        }
        self.intent_patterns = [
            ('policy_trend', r'(分析|趋势|导向|变化|总结|研判|热点|特征).*(政策|文件)|政策.*(分析|趋势|导向|变化|总结|研判|热点|特征)'),
            ('policy_compare', r'(对比|比较|区别|差异|不同|变化了什么)'),
            ('policy_lookup', r'(有哪些|列出|盘点|汇总|梳理).*(政策|文件)|哪些政策|什么政策'),
            ('policy_org', r'(.{2,20}(?:部|局|委|厅|署|政府|办公室)).*(发布|印发|制定|出台)|谁.*(发布|印发|制定|出台)'),
            ('policy_time', r'(\d{4}年|近\d+年|去年|今年|最近).*(政策|文件)|政策.*(\d{4}年|近\d+年|去年|今年|最近)'),
            ('policy_subsidy', r'(补贴|补助|资助|扶持|奖励|资金).*(多少|哪些|怎么|对象|范围)|哪些.*(补贴|补助|扶持)'),
            ('policy_recommendation', r'(建议|怎么做|怎么办|如何申请|如何准备|该怎么做)'),
        ]
        self.policy_type_rules = {
            '补贴扶持': ['补贴', '补助', '资助', '扶持', '奖励', '资金支持'],
            '监管执法': ['监管', '执法', '检查', '处罚', '监督', '整治'],
            '技术推广': ['技术', '科技', '推广', '示范', '数字化', '智能'],
            '产业发展': ['产业', '发展', '振兴', '园区', '基地', '加工'],
            '风险防控': ['疫情', '防控', '风险', '应急', '安全', '预警'],
            '基础建设': ['建设', '基础设施', '高标准农田', '工程', '改造'],
        }
        self.target_group_rules = {
            '农户': ['农户', '农民'],
            '合作社': ['合作社', '家庭农场'],
            '企业': ['企业', '公司', '经营主体', '生产经营组织'],
            '基层政府': ['县级人民政府', '乡镇人民政府', '村民委员会'],
            '养殖主体': ['养殖', '畜禽', '屠宰'],
            '农机主体': ['农机', '拖拉机', '联合收割机'],
        }
        self.industry_rules = {
            '粮食': ['粮食', '小麦', '玉米', '大豆', '水稻'],
            '种植': ['种植', '耕地', '农田', '播种'],
            '畜牧': ['畜牧', '养殖', '畜禽', '生猪'],
            '水产': ['渔业', '水产', '渔船'],
            '农机': ['农机', '农业机械', '拖拉机', '联合收割机'],
            '乡村振兴': ['乡村振兴', '和美乡村', '乡村建设'],
        }
        self.action_type_rules = {
            '补贴': ['补贴', '补助', '奖励'],
            '建设': ['建设', '改造', '完善'],
            '推广': ['推广', '示范', '应用'],
            '监管': ['监督', '监管', '检查'],
            '整治': ['整治', '治理'],
            '预警': ['预警', '应急', '监测'],
            '考核': ['考核', '责任制', '评价'],
        }

    def answer(self, question: str) -> Dict:
        """主入口：返回结构化答案"""
        understanding = self._understand_query(question)
        candidates = self._hybrid_retrieve(understanding)
        reranked = self._rerank(question, understanding, candidates)
        graph_view = self._build_graph_view(reranked)
        analysis = self._build_analysis(question, understanding, reranked, graph_view)
        return analysis

    def get_trend_report(self, start_year: int = None, end_year: int = None, topic: str = '') -> Dict:
        start_year = start_year or max(self.current_year - 5, 2020)
        end_year = end_year or self.current_year

        query = """
        MATCH (p:政策文件)
        WHERE ($start_year IS NULL OR toString(p.publish_date) CONTAINS toString($start_year)
               OR toString(p.publish_date) >= toString($start_year))
          AND ($end_year IS NULL OR toString(p.publish_date) <= toString($end_year))
          AND ($topic = '' OR p.name CONTAINS $topic OR coalesce(p.full_text, '') CONTAINS $topic)
        RETURN p
        ORDER BY p.publish_date ASC
        LIMIT 400
        """
        rows = self.neo4j.execute_query(query, {
            'start_year': str(start_year),
            'end_year': str(end_year),
            'topic': topic,
        })
        policies = [row['p'] for row in rows if row.get('p')]

        yearly = defaultdict(int)
        categories = Counter()
        keywords = Counter()
        for policy in policies:
            date_text = str(policy.get('publish_date', ''))
            year = self._extract_year_from_text(date_text)
            if year:
                yearly[str(year)] += 1
            categories[policy.get('category', '未分类')] += 1
            for keyword in self._extract_keywords(policy.get('name', ''))[:5]:
                keywords[keyword] += 1

        highlights = [
            f"{year}年发布 {count} 条" for year, count in sorted(yearly.items())[-5:]
        ]
        return {
            'success': True,
            'timeline': [{'year': year, 'count': count} for year, count in sorted(yearly.items())],
            'categories': [{'name': name, 'count': count} for name, count in categories.most_common(8)],
            'keywords': [{'name': name, 'count': count} for name, count in keywords.most_common(12)],
            'highlights': highlights,
            'total': len(policies),
            'topic': topic,
            'range': {'start_year': start_year, 'end_year': end_year},
        }

    def _understand_query(self, question: str) -> Dict:
        normalized = re.sub(r'\s+', ' ', question).strip()
        years = re.findall(r'(20\d{2})', normalized)
        year_range = self._parse_year_range(normalized, years)
        orgs = self._extract_orgs(normalized)
        regions = self._extract_regions(normalized)
        keywords = self._expand_keywords(self._extract_keywords(normalized))
        intent = self._detect_intent(normalized)
        user_role = self._infer_user_role(normalized)
        analysis_dimensions = self._infer_analysis_dimensions(intent, normalized, keywords)

        return {
            'original_question': question,
            'normalized_question': normalized,
            'intent': intent,
            'year_range': year_range,
            'organizations': orgs,
            'regions': regions,
            'keywords': keywords,
            'focus': self._infer_focus(intent, keywords),
            'user_role': user_role,
            'analysis_dimensions': analysis_dimensions,
        }

    def _detect_intent(self, question: str) -> str:
        for intent, pattern in self.intent_patterns:
            if re.search(pattern, question):
                return intent
        return 'policy_lookup' if self._extract_keywords(question) else 'general'

    def _infer_user_role(self, question: str) -> str:
        role_rules = {
            'farmer': ['农户', '农民', '种植户', '养殖户'],
            'cooperative': ['合作社', '家庭农场'],
            'enterprise': ['企业', '公司', '经营主体'],
            'government': ['政府', '部门', '主管部门', '乡镇'],
        }
        for role, words in role_rules.items():
            if any(word in question for word in words):
                return role
        return 'general'

    def _infer_analysis_dimensions(self, intent: str, question: str, keywords: List[str]) -> List[str]:
        dimensions = []
        if intent == 'policy_trend':
            dimensions.extend(['year_distribution', 'category_distribution', 'org_distribution', 'focus_terms'])
        if intent == 'policy_compare':
            dimensions.extend(['category_distribution', 'policy_type_distribution', 'target_group_distribution'])
        if intent == 'policy_subsidy':
            dimensions.extend(['target_group_distribution', 'action_type_distribution', 'policy_type_distribution'])
        if intent == 'policy_recommendation':
            dimensions.extend(['target_group_distribution', 'focus_terms'])
        if not dimensions:
            dimensions.extend(['category_distribution', 'focus_terms'])
        if any(word in keywords for word in ['机构', '部门', '发布']):
            dimensions.append('org_distribution')
        return list(dict.fromkeys(dimensions))

    def _parse_year_range(self, question: str, years: List[str]) -> Dict:
        if len(years) >= 2:
            return {'start': int(years[0]), 'end': int(years[1])}
        if len(years) == 1:
            year = int(years[0])
            if '近' in question:
                return {'start': year - 4, 'end': year}
            return {'start': year, 'end': year}
        near_match = re.search(r'近(\d+)年', question)
        if near_match:
            span = int(near_match.group(1))
            return {'start': self.current_year - span + 1, 'end': self.current_year}
        if '去年' in question:
            return {'start': self.current_year - 1, 'end': self.current_year - 1}
        if '今年' in question or '最近' in question:
            return {'start': self.current_year - 1, 'end': self.current_year}
        return {'start': None, 'end': None}

    def _extract_orgs(self, text: str) -> List[str]:
        org_patterns = [
            r'([^，。；、“”\s]{2,30}(?:部|局|委|厅|署|政府|办公室|人民政府))',
            r'(河北省农业农村厅|农业农村部|河北省人民政府)'
        ]
        orgs = []
        for pattern in org_patterns:
            orgs.extend(re.findall(pattern, text))
        return list(dict.fromkeys([org.strip() for org in orgs if len(org.strip()) > 1]))[:3]

    def _extract_regions(self, text: str) -> List[str]:
        regions = re.findall(r'([^，。；、“”\s]{2,12}(?:省|市|县|区|乡|镇|村))', text)
        common = ['河北', '石家庄', '保定', '唐山', '邯郸', '邢台', '衡水', '承德', '张家口', '秦皇岛', '沧州']
        for item in common:
            if item in text and item not in regions:
                regions.append(item)
        return list(dict.fromkeys(regions))[:4]

    def _extract_keywords(self, text: str) -> List[str]:
        keywords = []
        for word, flag in pseg.cut(text):
            if len(word) < 2 or word in self.stopwords:
                continue
            if flag.startswith(('n', 'v', 'a')):
                keywords.append(word)
        if not keywords:
            rough = re.findall(r'[\u4e00-\u9fff]{2,8}', text)
            keywords.extend([item for item in rough if item not in self.stopwords])
        return list(dict.fromkeys(keywords))[:8]

    def _expand_keywords(self, keywords: List[str]) -> List[str]:
        expanded = []
        for keyword in keywords:
            expanded.append(keyword)
            for root, syns in self.synonyms.items():
                if keyword == root or keyword in syns:
                    expanded.append(root)
                    expanded.extend(syns)
                elif root in keyword:
                    expanded.append(root)
                    expanded.extend(syns[:2])
        return list(dict.fromkeys([item for item in expanded if item and len(item) > 1]))[:12]

    def _infer_focus(self, intent: str, keywords: List[str]) -> str:
        if intent == 'policy_trend':
            return 'policy_trend'
        if intent == 'policy_subsidy' or any(word in keywords for word in ['补贴', '补助', '资金', '奖励']):
            return 'subsidy'
        if any(word in keywords for word in ['种植', '粮食', '小麦', '玉米', '大豆', '水稻']):
            return 'production'
        if any(word in keywords for word in ['技术', '科技', '智能', '数字化']):
            return 'innovation'
        return 'general_policy'

    def _build_policy_profile(self, policy: Dict) -> Dict:
        text = ' '.join([
            str(policy.get('name', '')),
            str(policy.get('title', '')),
            str(policy.get('full_text', ''))[:5000],
            str(policy.get('category', '')),
            str(policy.get('issuing_org', '')),
        ])
        return {
            'policy_type': self._match_rule_labels(text, self.policy_type_rules),
            'target_groups': self._match_rule_labels(text, self.target_group_rules),
            'industries': self._match_rule_labels(text, self.industry_rules),
            'action_types': self._match_rule_labels(text, self.action_type_rules),
            'policy_strength': self._infer_policy_strength(text),
        }

    def _match_rule_labels(self, text: str, rule_map: Dict[str, List[str]]) -> List[str]:
        labels = []
        for label, keywords in rule_map.items():
            if any(keyword in text for keyword in keywords):
                labels.append(label)
        return labels or ['未识别']

    def _infer_policy_strength(self, text: str) -> str:
        strong_words = ['必须', '严格', '严禁', '责任制', '处罚', '监督检查']
        medium_words = ['应当', '推进', '加强', '完善', '落实']
        if any(word in text for word in strong_words):
            return '强'
        if any(word in text for word in medium_words):
            return '中'
        return '弱'

    def _hybrid_retrieve(self, understanding: Dict) -> List[Dict]:
        graph_results = self._graph_retrieve(understanding)
        text_results = self._text_retrieve(understanding)
        merged = {}

        for bucket_name, items in [('graph', graph_results), ('text', text_results)]:
            for item in items:
                key = item['policy'].get('name') or item['policy'].get('title') or str(item['policy'])
                if key not in merged:
                    merged[key] = item
                    merged[key]['channels'] = [bucket_name]
                else:
                    merged[key]['graph_score'] = max(merged[key].get('graph_score', 0), item.get('graph_score', 0))
                    merged[key]['text_score'] = max(merged[key].get('text_score', 0), item.get('text_score', 0))
                    merged[key]['match_reasons'] = list(dict.fromkeys(merged[key].get('match_reasons', []) + item.get('match_reasons', [])))
                    merged[key]['channels'].append(bucket_name)
                    merged[key]['relations'] = merged[key].get('relations', []) + item.get('relations', [])

        return list(merged.values())

    def _graph_retrieve(self, understanding: Dict) -> List[Dict]:
        rows = self.neo4j.execute_query(
            """
            MATCH (p:政策文件)
            OPTIONAL MATCH (org)-[r1]->(p)
            OPTIONAL MATCH (p)-[r2]->(topic)
            RETURN p, collect(DISTINCT org.name) AS orgs,
                   collect(DISTINCT type(r1)) AS org_rels,
                   collect(DISTINCT topic.name) AS related_nodes,
                   collect(DISTINCT type(r2)) AS topic_rels
            LIMIT 500
            """
        )
        results = []
        for row in rows:
            policy = row.get('p') or {}
            orgs = [org for org in row.get('orgs', []) if org]
            if orgs and self._get_policy_org(policy) == '未知机构':
                policy['issuing_org'] = '、'.join(orgs[:3])
            score, reasons = self._score_policy(policy, understanding)
            if understanding['organizations'] and any(org in ' '.join(orgs) for org in understanding['organizations']):
                score += 3.5
                reasons.append('发文机构匹配')
            related_nodes = [node for node in row.get('related_nodes', []) if node]
            related_blob = ' '.join(related_nodes)
            keyword_matches = [k for k in understanding['keywords'] if k in related_blob]
            if keyword_matches:
                score += min(4.0, len(keyword_matches) * 1.2)
                reasons.append('图谱关联主题命中')
            if score <= 0:
                continue
            results.append({
                'policy': policy,
                'profile': self._build_policy_profile(policy),
                'graph_score': round(score, 3),
                'text_score': 0,
                'match_reasons': list(dict.fromkeys(reasons)),
                'relations': self._compact_relations(orgs, related_nodes, row.get('org_rels', []), row.get('topic_rels', [])),
            })
        return results

    def _text_retrieve(self, understanding: Dict) -> List[Dict]:
        rows = self.neo4j.execute_query(
            """
            MATCH (p:政策文件)
            OPTIONAL MATCH (org)-[r]->(p)
            RETURN p, collect(DISTINCT org.name) AS orgs, collect(DISTINCT type(r)) AS org_rels
            ORDER BY p.publish_date DESC
            LIMIT 500
            """
        )
        results = []
        for row in rows:
            policy = row.get('p') or {}
            orgs = [org for org in row.get('orgs', []) if org]
            if orgs and self._get_policy_org(policy) == '未知机构':
                policy['issuing_org'] = '、'.join(orgs[:3])
            score, reasons = self._score_policy(policy, understanding)
            if score <= 0:
                continue
            results.append({
                'policy': policy,
                'profile': self._build_policy_profile(policy),
                'graph_score': 0,
                'text_score': round(score, 3),
                'match_reasons': list(dict.fromkeys(reasons)),
                'relations': self._compact_relations(orgs, [], row.get('org_rels', []), []),
            })
        return results

    def _score_policy(self, policy: Dict, understanding: Dict) -> Tuple[float, List[str]]:
        title = str(policy.get('name', ''))
        full_text = str(policy.get('full_text', ''))
        category = str(policy.get('category', ''))
        date_text = str(policy.get('publish_date', ''))
        haystack = ' '.join([title, full_text[:3000], category])
        score = 0.0
        reasons = []

        matched_keywords = []
        for keyword in understanding['keywords']:
            occurrences = haystack.count(keyword)
            if occurrences:
                bonus = 2.8 if keyword in title else 1.3
                score += bonus + min(2.0, occurrences * 0.2)
                matched_keywords.append(keyword)
        if matched_keywords:
            reasons.append('关键词命中：' + '、'.join(matched_keywords[:4]))

        year = self._extract_year_from_text(date_text)
        start = understanding['year_range']['start']
        end = understanding['year_range']['end']
        if year and start and end and start <= year <= end:
            score += 2.5
            reasons.append(f'时间范围匹配（{year}）')
        elif start and end and year:
            distance = min(abs(year - start), abs(year - end))
            score += max(0, 1.2 - distance * 0.25)

        region_hits = [region for region in understanding['regions'] if region in haystack]
        if region_hits:
            score += min(2.0, len(region_hits) * 0.8)
            reasons.append('地区命中：' + '、'.join(region_hits[:3]))

        org_hits = [org for org in understanding['organizations'] if org in haystack]
        if org_hits:
            score += min(3.0, len(org_hits) * 1.2)
            reasons.append('机构命中：' + '、'.join(org_hits[:2]))

        if understanding['intent'] == 'policy_analysis':
            score += 0.8
        if understanding['focus'] == 'subsidy' and any(word in haystack for word in ['补贴', '补助', '资助', '扶持']):
            score += 1.4
        if understanding['focus'] == 'innovation' and any(word in haystack for word in ['科技', '技术', '数字', '智能']):
            score += 1.4

        return score, reasons

    def _compact_relations(self, orgs: List[str], topics: List[str], org_rels: List[str], topic_rels: List[str]) -> List[Dict]:
        relations = []
        for org in orgs[:3]:
            relations.append({'type': (org_rels[0] if org_rels else '发布'), 'target': org})
        for topic in topics[:5]:
            relations.append({'type': (topic_rels[0] if topic_rels else '关联'), 'target': topic})
        return relations[:6]

    def _rerank(self, question: str, understanding: Dict, candidates: List[Dict]) -> List[Dict]:
        for item in candidates:
            policy = item['policy']
            profile = item.get('profile', {})
            title = str(policy.get('name', ''))
            channels = item.get('channels', [])
            score = item.get('graph_score', 0) + item.get('text_score', 0)
            if len(channels) > 1:
                score += 1.8
            if title and question[:4] and question[:4] in title:
                score += 1.2
            if understanding['focus'] == 'subsidy' and '补贴扶持' in profile.get('policy_type', []):
                score += 1.6
            if understanding['intent'] == 'policy_compare' and len(profile.get('policy_type', [])) > 0:
                score += 0.8
            freshness = self._freshness_bonus(policy.get('publish_date', ''))
            score += freshness
            item['final_score'] = round(score, 3)
            item['confidence'] = min(0.98, round(0.35 + score / 18, 3))
            item['evidence'] = self._extract_evidence_snippets(policy, understanding)
        ranked = sorted(candidates, key=lambda x: x.get('final_score', 0), reverse=True)
        return ranked[:12]

    def _freshness_bonus(self, date_text: str) -> float:
        year = self._extract_year_from_text(str(date_text))
        if not year:
            return 0.0
        distance = max(0, self.current_year - year)
        return max(0.0, 1.2 - distance * 0.15)

    def _split_text_sentences(self, text: str) -> List[str]:
        normalized = str(text).replace('\r', ' ').replace('\n', ' ')
        normalized = re.sub(r'\s+', ' ', normalized)
        parts = re.split(r'(?<=[。！？；])\s*', normalized)
        sentences = []
        for part in parts:
            sentence = part.strip(' ，；。')
            if len(sentence) >= 12:
                sentences.append(sentence)
        return sentences

    def _extract_readable_quote(self, text: str, term: str = '') -> str:
        normalized = str(text).replace('\n', ' ').replace('\r', ' ')
        normalized = re.sub(r'\s+', ' ', normalized)
        if not normalized:
            return ''

        sentences = self._split_text_sentences(normalized)
        if sentences:
            if term:
                best_sentence = ''
                best_score = -1
                for sentence in sentences:
                    score = sentence.count(term) * 3
                    if term in sentence:
                        score += 5
                    if len(sentence) > 120:
                        score -= 1
                    if score > best_score:
                        best_score = score
                        best_sentence = sentence
                if best_sentence:
                    return best_sentence[:180]
            return sentences[0][:180]

        if term:
            pos = normalized.find(term)
            if pos != -1:
                start = max(0, pos - 70)
                end = min(len(normalized), pos + 110)
                snippet = normalized[start:end].strip(' ，；。')
                if len(snippet) < 36:
                    end = min(len(normalized), pos + 160)
                    snippet = normalized[start:end].strip(' ，；。')
                return snippet

        return normalized[:160].strip(' ，；。')

    def _build_evidence_summary(self, policy: Dict, understanding: Dict, item: Dict) -> str:
        profile = item.get('profile', {})
        title = policy.get('name', '该政策')
        keywords = [word for word in understanding.get('keywords', []) if word and word in (policy.get('name', '') + str(policy.get('full_text', '')))]
        keyword_text = '、'.join(keywords[:3]) if keywords else '当前问题主题'
        policy_type = '、'.join(profile.get('policy_type', [])[:2]) if profile.get('policy_type') else policy.get('category', '相关政策')
        target_text = '、'.join(profile.get('target_groups', [])[:2]) if profile.get('target_groups') else '相关对象'
        return f"该文件可直接支撑“{keyword_text}”相关判断，重点体现为{policy_type}导向，并覆盖{target_text}。"

    def _get_policy_org(self, policy: Dict) -> str:
        candidate_fields = [
            'issuing_org',
            'issuing_department',
            'issuer',
            'department',
            'source_org',
            'source',
            'organization',
            '发布机构',
            '发布单位',
            '发文机关',
            '发文机构',
            '发布部门',
            '牵头单位',
        ]
        for field in candidate_fields:
            value = policy.get(field)
            if value and str(value).strip():
                return str(value).strip()
        return '未知机构'

    def _build_evidence_highlights(self, reasons: List[str]) -> List[str]:
        highlights = []
        for reason in reasons:
            if '关键词命中：' in reason:
                highlights.append('命中主题：' + reason.split('关键词命中：', 1)[1])
            elif '地区命中：' in reason:
                highlights.append('命中地区：' + reason.split('地区命中：', 1)[1])
            elif '机构命中：' in reason:
                highlights.append('命中机构：' + reason.split('机构命中：', 1)[1])
            elif '时间范围匹配' in reason:
                highlights.append(reason)
        return highlights[:3]

    def _extract_evidence_snippets(self, policy: Dict, understanding: Dict) -> List[Dict]:
        text = str(policy.get('full_text', ''))
        title = str(policy.get('name', ''))
        snippets = []
        seen_quotes = set()
        search_terms = understanding['keywords'][:6] or [title[:6]]
        if not text:
            summary = str(policy.get('summary') or title)
            return [{'quote': self._extract_readable_quote(summary), 'reason': '文档摘要/标题证据'}]

        for term in search_terms:
            pos = text.find(term)
            if pos == -1:
                continue
            quote = self._extract_readable_quote(text, term)
            if quote and quote not in seen_quotes:
                seen_quotes.add(quote)
                snippets.append({'quote': quote, 'reason': f'命中主题“{term}”'})
            if len(snippets) >= 2:
                break

        if not snippets:
            snippets.append({'quote': self._extract_readable_quote(text), 'reason': '政策正文核心表述'})
        return snippets

    def _build_graph_view(self, reranked: List[Dict]) -> Dict:
        nodes = []
        edges = []
        seen_nodes = set()
        for item in reranked[:5]:
            policy = item['policy']
            policy_name = policy.get('name', '未知政策')
            if policy_name not in seen_nodes:
                seen_nodes.add(policy_name)
                nodes.append({'id': policy_name, 'name': policy_name, 'category': '政策文件', 'score': item.get('final_score', 0)})
            for relation in item.get('relations', [])[:4]:
                target = relation.get('target')
                if not target:
                    continue
                if target not in seen_nodes:
                    seen_nodes.add(target)
                    nodes.append({'id': target, 'name': target, 'category': relation.get('type', '关联')})
                edges.append({'source': policy_name, 'target': target, 'relation': relation.get('type', '关联')})
        return {'nodes': nodes, 'edges': edges}

    def _build_analysis(self, question: str, understanding: Dict, reranked: List[Dict], graph_view: Dict) -> Dict:
        top_items = reranked[:5]
        source_policies = [item['policy'] for item in top_items]
        intent = understanding['intent']
        analytics = self._compute_dataset_analytics(reranked, understanding)
        answer_markdown = self._compose_answer_markdown(question, understanding, top_items, analytics)
        ai_summary = self._ai_enhance(question, understanding, top_items)
        summary_text = self._generate_dynamic_summary(question, understanding, top_items, analytics)
        if ai_summary:
            answer_markdown += '\n\n## 专家解读\n\n' + ai_summary

        evidence_cards = []
        for item in top_items:
            policy = item['policy']
            evidence_cards.append({
                'policy_name': policy.get('name', '未知政策'),
                'publish_date': policy.get('publish_date') or '发布时间待补全',
                'category': policy.get('category', '未分类'),
                'score': item.get('final_score', 0),
                'confidence': item.get('confidence', 0),
                'summary': self._build_evidence_summary(policy, understanding, item),
                'highlights': self._build_evidence_highlights(item.get('match_reasons', [])),
                'snippets': item.get('evidence', []),
                'url': policy.get('url', ''),
            })

        timeline = self._build_timeline([item['policy'] for item in reranked[:12]])
        recommendations = self._build_followups(understanding)
        confidence = round(sum(item.get('confidence', 0.5) for item in top_items) / max(1, len(top_items)), 3)

        special_analysis = self._build_special_analysis(understanding, analytics, top_items)
        return {
            'answer': answer_markdown,
            'summary': summary_text,
            'count': len(reranked),
            'data': source_policies,
            'intent': intent,
            'query_understanding': understanding,
            'evidence': evidence_cards,
            'sources': [{
                'name': policy.get('name', '未知政策'),
                'date': policy.get('publish_date', '未知时间'),
                'category': policy.get('category', '未分类'),
                'org': self._get_policy_org(policy),
                'url': policy.get('url', ''),
            } for policy in source_policies],
            'graph': graph_view,
            'timeline': timeline,
            'recommendations': recommendations,
            'confidence': confidence,
            'analysis_mode': 'expert_hybrid_retrieval',
            'analytics': analytics,
            'special_analysis': special_analysis,
            'ai_enhanced': ai_summary is not None,
        }

    def _compose_answer_markdown(self, question: str, understanding: Dict, top_items: List[Dict], analytics: Dict) -> str:
        if not top_items:
            return (
                '## 核心判断\n\n'
                '当前未检索到足够匹配的政策证据，暂时无法形成稳定判断。建议补充更明确的时间、机构或产业关键词后继续分析。\n\n'
                '## 建议改问\n\n'
                '- 河北省农业农村厅近三年的补贴政策有哪些？\n'
                '- 大豆玉米带状复合种植相关政策有哪些？\n'
                '- 2025 年粮食安全相关政策趋势如何？'
            )

        intro = self._rule_based_summary(question, understanding, top_items, analytics)
        lines = ['## 核心判断', '', intro, '']
        lines.append('## 分析依据')
        lines.append('')
        lines.extend(self._build_analysis_basis_lines(understanding, analytics))
        lines.append('')
        lines.append('## 代表性证据')
        lines.append('')
        for idx, item in enumerate(top_items[:3], 1):
            policy = item['policy']
            evidence_summary = self._build_evidence_summary(policy, understanding, item)
            first_snippet = item.get('evidence', [{}])[0].get('quote', '')
            lines.append(f"### {idx}. {policy.get('name', '未知政策')}")
            lines.append(f"- 证据作用：{evidence_summary}  ")
            lines.append(f"- 发布时间：{policy.get('publish_date') or '发布时间待补全'}  ")
            lines.append(f"- 政策类型：{policy.get('category', '未分类')}  ")
            if first_snippet:
                lines.append(f"- 关键摘录：{first_snippet}")
            if policy.get('url'):
                lines.append(f"- 来源链接：{policy.get('url')}")
            lines.append('')

        if understanding['intent'] == 'policy_compare':
            lines.append('## 对比观察')
            lines.append('')
            lines.extend(self._comparison_lines(top_items, understanding, analytics))
        elif understanding['intent'] == 'policy_subsidy':
            lines.append('## 补贴观察')
            lines.append('')
            lines.extend(self._subsidy_lines(top_items, understanding, analytics))
        elif understanding['intent'] == 'policy_trend':
            lines.append('## 趋势观察')
            lines.append('')
            lines.extend(self._analysis_insight_lines(top_items, understanding, analytics))
        elif understanding['intent'] == 'policy_recommendation':
            lines.append('## 行动建议')
            lines.append('')
            lines.extend(self._recommendation_lines(understanding, analytics))
        else:
            lines.append('## 使用建议')
            lines.append('')
            lines.append('- 建议优先阅读排名前 3 的政策文件，确认适用对象、执行口径与关键要求。')
            lines.append('- 若需要汇报展示，可继续按年份、机构或主题生成更细的专项分析。')
        return '\n'.join(lines)

    def _build_analysis_basis_lines(self, understanding: Dict, analytics: Dict) -> List[str]:
        top_policy_type = analytics.get('policy_type_distribution', [{}])[0].get('name', '未识别') if analytics.get('policy_type_distribution') else '未识别'
        top_target_group = analytics.get('target_group_distribution', [{}])[0].get('name', '未识别') if analytics.get('target_group_distribution') else '未识别'
        lines = []
        lines.append(f"- 时间特征：样本覆盖 {analytics.get('year_span', '未知')}，整体呈现“{analytics.get('trend_direction', '趋势不明显')}”特征。")
        lines.append(f"- 结构特征：当前命中文件主要集中在 {analytics.get('top_category', '未识别')}，主导政策类型为 {top_policy_type}。")
        lines.append(f"- 对象特征：政策重点覆盖对象主要为 {top_target_group}，发文主体以 {analytics.get('top_org', '未识别')} 为主。")
        if analytics.get('focus_terms'):
            lines.append(f"- 主题特征：高频关注点集中在 {'、'.join(analytics.get('focus_terms', [])[:6])}。")
        lines.append(f"- 综合判断：{analytics.get('conclusion', '当前样本不足以形成稳定判断。')}")
        return lines

    def _analysis_insight_lines(self, top_items: List[Dict], understanding: Dict, analytics: Dict) -> List[str]:
        lines = []
        categories = Counter(item['policy'].get('category', '未分类') for item in top_items)
        years = Counter(str(self._extract_year_from_text(item['policy'].get('publish_date', '')) or '未知') for item in top_items)
        top_policy_types = analytics.get('policy_type_distribution', [])[:3]
        top_targets = analytics.get('target_group_distribution', [])[:3]
        lines.append(f"- 时间范围：{understanding['year_range'].get('start') or '不限'} 至 {understanding['year_range'].get('end') or '不限'}")
        lines.append(f"- 重点类别：{', '.join([name for name, _ in categories.most_common(3)]) or '未识别'}")
        lines.append(f"- 活跃年份：{', '.join([year for year, _ in years.most_common(3)]) or '未识别'}")
        if top_policy_types:
            lines.append(f"- 政策类型结构：{', '.join([item.get('name', '未识别') for item in top_policy_types])}")
        if top_targets:
            lines.append(f"- 重点作用对象：{', '.join([item.get('name', '未识别') for item in top_targets])}")
        if analytics.get('trend_direction'):
            lines.append(f"- 趋势方向：{analytics.get('trend_direction')}")
        lines.append(f"- 综合判断：{analytics.get('conclusion', '当前政策重点呈现出主题聚焦和连续发布特征。')}")
        return lines

    def _comparison_lines(self, top_items: List[Dict], understanding: Dict, analytics: Dict) -> List[str]:
        policy_types = [item.get('name', '未识别') for item in analytics.get('policy_type_distribution', [])[:3]]
        target_groups = [item.get('name', '未识别') for item in analytics.get('target_group_distribution', [])[:3]]
        action_types = [item.get('name', '未识别') for item in analytics.get('action_type_distribution', [])[:3]]
        industries = [item.get('name', '未识别') for item in analytics.get('industry_distribution', [])[:3]]
        lines = []
        lines.append(f"- 共同点：当前命中政策都围绕 {analytics.get('top_category', '相关政策')} 展开，主导机构集中在 {analytics.get('top_org', '相关部门')}。")
        if policy_types:
            lines.append(f"- 主要差异维度一：政策类型差异，样本主要分布在 {'、'.join(policy_types)}。")
        if target_groups:
            lines.append(f"- 主要差异维度二：覆盖对象差异，重点涉及 {'、'.join(target_groups)}。")
        if action_types:
            lines.append(f"- 主要差异维度三：执行动作差异，突出表现为 {'、'.join(action_types)}。")
        if industries:
            lines.append(f"- 产业侧重：当前对比样本主要覆盖 {'、'.join(industries)}。")
        lines.append(f"- 对比结论：{analytics.get('conclusion', '当前样本显示差异主要集中在对象、动作和类型层面。')}")
        lines.append('- 建议继续细化到“年份 vs 年份”或“主题 vs 主题”继续做交叉对比。')
        return lines

    def _subsidy_lines(self, top_items: List[Dict], understanding: Dict, analytics: Dict) -> List[str]:
        top_targets = [item.get('name', '未识别') for item in analytics.get('target_group_distribution', [])[:4]]
        top_actions = [item.get('name', '未识别') for item in analytics.get('action_type_distribution', [])[:4]]
        top_types = [item.get('name', '未识别') for item in analytics.get('policy_type_distribution', [])[:4]]
        focus_terms = analytics.get('focus_terms', [])[:4]
        lines = []
        if top_targets:
            lines.append(f"- 重点扶持对象：{'、'.join(top_targets)}。")
        if top_types:
            lines.append(f"- 扶持政策结构：{'、'.join(top_types)}。")
        if top_actions:
            lines.append(f"- 常见扶持动作：{'、'.join(top_actions)}。")
        if focus_terms:
            lines.append(f"- 当前补贴导向关键词：{'、'.join(focus_terms)}。")
        lines.append(f"- 补贴分析结论：{analytics.get('conclusion', '当前补贴政策主要集中在重点对象、重点任务和执行动作上。')}")
        lines.append('- 建议下一步重点追问：申报对象、申报条件、补贴标准、执行部门、时间节点。')
        return lines

    def _recommendation_lines(self, understanding: Dict, analytics: Dict) -> List[str]:
        role_map = {
            'farmer': '农户/种植养殖主体',
            'cooperative': '合作社/家庭农场',
            'enterprise': '企业/经营主体',
            'government': '基层政府/主管部门',
            'general': '普通咨询者',
        }
        user_role = role_map.get(understanding.get('user_role', 'general'), '普通咨询者')
        top_targets = analytics.get('target_group_distribution', [])[:3]
        top_actions = analytics.get('action_type_distribution', [])[:3]
        focus_terms = analytics.get('focus_terms', [])[:4]
        lines = [f"- 当前识别你的提问更偏向：{user_role} 场景。"]
        if top_targets:
            lines.append(f"- 建议优先核对自身是否属于重点覆盖对象：{'、'.join([item.get('name', '未识别') for item in top_targets])}。")
        if top_actions:
            lines.append(f"- 建议优先关注政策动作类型：{'、'.join([item.get('name', '未识别') for item in top_actions])}。")
        if focus_terms:
            lines.append(f"- 建议围绕这些关键词继续细问：{'、'.join(focus_terms)}。")
        lines.append('- 下一步可继续追问申报条件、执行部门、补贴标准和时间要求。')
        return lines

    def _compute_dataset_analytics(self, reranked: List[Dict], understanding: Dict) -> Dict:
        sample = reranked[:12]
        policies = [item['policy'] for item in sample]
        if not policies:
            return {
                'sample_size': 0,
                'year_span': '未知',
                'top_category': '未识别',
                'top_org': '未识别',
                'focus_terms': [],
                'trend_direction': '未知',
                'year_distribution': [],
                'category_distribution': [],
                'org_distribution': [],
                'policy_type_distribution': [],
                'target_group_distribution': [],
                'industry_distribution': [],
                'action_type_distribution': [],
                'strength_distribution': [],
                'conclusion': '未检索到足够样本，暂时无法形成稳定结论。'
            }

        years = []
        categories = Counter()
        orgs = Counter()
        keywords = Counter()
        policy_types = Counter()
        target_groups = Counter()
        industries = Counter()
        action_types = Counter()
        strengths = Counter()

        for item in sample:
            policy = item['policy']
            profile = item.get('profile', self._build_policy_profile(policy))
            year = self._extract_year_from_text(policy.get('publish_date', ''))
            if year:
                years.append(year)
            categories[policy.get('category', '未分类')] += 1
            orgs[self._get_policy_org(policy)] += 1
            for label in profile.get('policy_type', []):
                policy_types[label] += 1
            for label in profile.get('target_groups', []):
                target_groups[label] += 1
            for label in profile.get('industries', []):
                industries[label] += 1
            for label in profile.get('action_types', []):
                action_types[label] += 1
            strengths[profile.get('policy_strength', '未识别')] += 1
            for keyword in self._extract_keywords(policy.get('name', ''))[:5]:
                if keyword not in understanding.get('organizations', []):
                    keywords[keyword] += 1

        year_span = f"{min(years)} - {max(years)}" if years else '未知'
        trend_direction = self._estimate_trend_direction(years)
        top_category = categories.most_common(1)[0][0] if categories else '未识别'
        top_org = orgs.most_common(1)[0][0] if orgs else '未识别'
        focus_terms = [word for word, _ in keywords.most_common(8)]
        conclusion = self._generate_conclusion(understanding, len(policies), top_category, top_org, trend_direction, focus_terms)

        return {
            'sample_size': len(policies),
            'year_span': year_span,
            'top_category': top_category,
            'top_org': top_org,
            'focus_terms': focus_terms,
            'trend_direction': trend_direction,
            'year_distribution': [{'year': year, 'count': count} for year, count in sorted(Counter(years).items())],
            'category_distribution': [{'name': name, 'count': count} for name, count in categories.most_common()],
            'org_distribution': [{'name': name, 'count': count} for name, count in orgs.most_common(8)],
            'policy_type_distribution': [{'name': name, 'count': count} for name, count in policy_types.most_common()],
            'target_group_distribution': [{'name': name, 'count': count} for name, count in target_groups.most_common()],
            'industry_distribution': [{'name': name, 'count': count} for name, count in industries.most_common()],
            'action_type_distribution': [{'name': name, 'count': count} for name, count in action_types.most_common()],
            'strength_distribution': [{'name': name, 'count': count} for name, count in strengths.most_common()],
            'conclusion': conclusion,
        }

    def _estimate_trend_direction(self, years: List[int]) -> str:
        if len(years) < 2:
            return '样本不足，趋势不明显'
        counter = Counter(years)
        sorted_pairs = sorted(counter.items())
        if len(sorted_pairs) < 2:
            return '年份集中，趋势平稳'
        first = sorted_pairs[0][1]
        last = sorted_pairs[-1][1]
        if last > first:
            return '近年关注度上升'
        if last < first:
            return '早期更集中，近年趋稳'
        return '整体保持平稳'

    def _generate_conclusion(self, understanding: Dict, sample_size: int, top_category: str, top_org: str, trend_direction: str, focus_terms: List[str]) -> str:
        keyword_text = '、'.join(focus_terms[:4]) if focus_terms else '相关主题'
        if understanding['intent'] == 'policy_trend':
            return f"基于 {sample_size} 条高相关政策样本，当前主题主要由 {top_org} 主导发布，政策类型以 {top_category} 为主，整体呈现“{trend_direction}”特征，重点聚焦在 {keyword_text}。"
        if understanding['intent'] == 'policy_compare':
            return f"基于 {sample_size} 条高相关政策样本，对比结果显示该主题差异主要集中在政策类型、覆盖对象和执行侧重点上，当前样本中 {top_org} 与 {top_category} 最为突出，核心关键词包括 {keyword_text}。"
        if understanding['intent'] == 'policy_subsidy':
            return f"基于 {sample_size} 条高相关政策样本，系统判断补贴扶持是该问题的核心主线，主要发布主体为 {top_org}，重点围绕 {keyword_text} 展开。"
        if understanding['intent'] == 'policy_recommendation':
            return f"基于 {sample_size} 条高相关政策样本，系统判断当前问题更适合按对象、动作和执行要求来拆解，当前重点由 {top_org} 主导，核心涉及 {keyword_text}。"
        return f"基于 {sample_size} 条高相关政策样本，系统判断该问题对应的核心政策重心集中在 {top_category}，主要发布主体为 {top_org}，重点涉及 {keyword_text}。"

    def _generate_dynamic_summary(self, question: str, understanding: Dict, top_items: List[Dict], analytics: Dict) -> str:
        ai_summary = self._ai_summary(question, understanding, top_items, analytics)
        if ai_summary:
            return ai_summary
        return self._rule_based_summary(question, understanding, top_items, analytics)

    def _ai_summary(self, question: str, understanding: Dict, top_items: List[Dict], analytics: Dict) -> str:
        if not self.ai.available or not top_items:
            return None
        top_titles = [item['policy'].get('name', '未知政策') for item in top_items[:3]]
        prompt = (
            f"用户问题：{question}\n"
            f"意图：{understanding.get('intent')}\n"
            f"样本量：{analytics.get('sample_size', 0)}\n"
            f"时间覆盖：{analytics.get('year_span', '未知')}\n"
            f"主导类别：{analytics.get('top_category', '未识别')}\n"
            f"主导机构：{analytics.get('top_org', '未识别')}\n"
            f"高频主题：{'、'.join(analytics.get('focus_terms', [])[:6]) or '无'}\n"
            f"核心证据：{'；'.join(top_titles)}\n\n"
            "请输出一段 70~120 字的中文顶部摘要，用于页面最上方展示。"
            "要求：1）口吻像汇报首页的核心判断；2）先说结论，再点出政策重心；3）不要写“基于X条样本”“系统判断”；4）不要罗列，不要分点；5）只能输出一段正文。"
        )
        result = self.ai.ask(
            prompt,
            system_prompt='你是一名农业政策分析专家，请输出适合放在页面顶部的核心判断式摘要，语言克制、明确、像汇报结论。',
            temperature=0.6,
            max_tokens=180
        )
        if not result:
            return None
        return result.strip().replace('\n', ' ')

    def _rule_based_summary(self, question: str, understanding: Dict, top_items: List[Dict], analytics: Dict) -> str:
        if not top_items:
            return '当前未检索到足够证据，建议补充更明确的时间、机构或主题后再分析。'
        intent = understanding.get('intent')
        titles = [item['policy'].get('name', '未知政策') for item in top_items[:3]]
        focus_terms = '、'.join(analytics.get('focus_terms', [])[:4]) or '相关主题'
        top_category = analytics.get('top_category', '未识别')
        top_org = analytics.get('top_org', '相关部门')
        trend_direction = analytics.get('trend_direction', '整体平稳')
        top_policy_type = analytics.get('policy_type_distribution', [{}])[0].get('name', '未识别') if analytics.get('policy_type_distribution') else '未识别'
        top_target = analytics.get('target_group_distribution', [{}])[0].get('name', '未识别') if analytics.get('target_group_distribution') else '未识别'

        templates = {
            'policy_trend': [
                f"{focus_terms}已成为近年持续强化的政策主线，发文重点集中在{top_category}方向，整体呈现“{trend_direction}”特征。",
                f"当前主题的政策关注度正持续向{top_category}聚拢，{top_org}是主要推动力量，政策重心仍在深化。",
                f"围绕{focus_terms}的政策布局已从零散发文转向连续推进，当前重点明确落在{top_category}方向。"
            ],
            'policy_compare': [
                f"当前样本的关键差异不在有无政策，而在政策重心的迁移，主要体现在{top_policy_type}、{top_target}和执行侧重点上。",
                f"对比结果显示，相关政策已出现明显分化，变化重点主要集中在{top_policy_type}和{top_target}层面。",
                f"这组政策更能说明重心调整而非简单增减，核心差异主要落在{top_policy_type}、对象覆盖和执行动作上。"
            ],
            'policy_subsidy': [
                f"当前补贴政策的重心并不平均分布，而是明显向{top_target}倾斜，政策支持主要围绕{focus_terms}展开。",
                f"从命中文件看，补贴扶持已形成较清晰的支持链条，重点对象是{top_target}，重点方向集中在{focus_terms}。",
                f"当前补贴安排更强调把资源投向{top_target}及关键环节，政策主线以{top_policy_type}为主。"
            ],
            'policy_recommendation': [
                f"这类问题更适合按对象、动作和执行条件拆解，优先围绕{top_target}和{top_policy_type}展开，才能更快落到可操作层面。",
                f"如果要把这批政策转成可执行方案，优先应核对{top_target}是否适配，再看{top_policy_type}如何落地。",
                f"当前样本最有价值的不是泛读政策，而是先识别对象，再顺着{top_policy_type}路径继续追问具体条件。"
            ],
            'general': [
                f"当前问题对应的政策重心已经比较清晰，重点主要落在{top_category}方向，{top_org}是主要发文主体。",
                f"相关政策并非零散出现，而是已经围绕{focus_terms}形成了较稳定的关注方向，发文力量集中在{top_org}等部门。",
                f"从当前命中的高相关政策看，{top_category}是最核心的政策落点，整体导向较为集中。"
            ]
        }
        choices = templates.get(intent, templates['general'])
        seed = sum(ord(ch) for ch in question) % len(choices) if choices else 0
        return choices[seed]

    def _ai_enhance(self, question: str, understanding: Dict, top_items: List[Dict]) -> str:
        if not self.ai.available or not top_items:
            return None
        context_lines = []
        for item in top_items[:5]:
            policy = item['policy']
            context_lines.append(
                f"- {policy.get('name', '未知政策')} | {policy.get('publish_date', '未知时间')} | "
                f"{policy.get('category', '未分类')} | 匹配依据：{'；'.join(item.get('match_reasons', [])[:3])}"
            )
        prompt = (
            f"用户问题：{question}\n"
            f"查询理解：意图={understanding['intent']}，关键词={understanding['keywords']}，时间={understanding['year_range']}\n\n"
            f"检索到的高相关政策如下：\n" + '\n'.join(context_lines) +
            "\n\n请基于这些证据，输出 2 段专家视角中文解读，强调政策重点、适用价值和应继续关注的方向。"
        )
        return self.ai.ask(prompt, system_prompt='你是一名严谨的农业政策分析专家。回答必须基于给定证据，不要虚构。', temperature=0.4, max_tokens=600)

    def _build_comparison_special_analysis(self, analytics: Dict, top_items: List[Dict], understanding: Dict) -> Dict:
        compare_years = self._extract_compare_years(understanding)
        if len(compare_years) == 2:
            rows = self._build_year_comparison_rows(top_items, compare_years)
            if rows:
                return {
                    'type': 'comparison',
                    'title': f'{compare_years[0]}年 vs {compare_years[1]}年对比分析',
                    'columns': ['比较维度', f'{compare_years[0]}年', f'{compare_years[1]}年'],
                    'rows': rows,
                }

        rows = []
        year_dist = analytics.get('year_distribution', [])[:4]
        category_dist = analytics.get('category_distribution', [])[:3]
        policy_type_dist = analytics.get('policy_type_distribution', [])[:3]
        target_group_dist = analytics.get('target_group_distribution', [])[:3]
        focus_terms = analytics.get('focus_terms', [])[:4]

        if year_dist:
            rows.append([
                '年份分布',
                '；'.join([f"{item.get('year')}年 {item.get('count')} 条" for item in year_dist]),
                analytics.get('trend_direction', '趋势平稳')
            ])
        if category_dist:
            rows.append([
                '政策类别',
                '；'.join([f"{item.get('name')}({item.get('count')})" for item in category_dist]),
                analytics.get('top_category', '未识别')
            ])
        if policy_type_dist:
            rows.append([
                '政策类型',
                '；'.join([f"{item.get('name')}({item.get('count')})" for item in policy_type_dist]),
                '类型差异较明显'
            ])
        if target_group_dist:
            rows.append([
                '覆盖对象',
                '；'.join([f"{item.get('name')}({item.get('count')})" for item in target_group_dist]),
                '对象覆盖存在侧重'
            ])
        if focus_terms:
            rows.append([
                '高频主题',
                '、'.join(focus_terms),
                analytics.get('conclusion', '当前样本显示主题存在结构性差异。')
            ])

        if not rows and top_items:
            for item in top_items[:3]:
                policy = item['policy']
                rows.append([
                    policy.get('publish_date', '未知时间'),
                    policy.get('name', '未知政策'),
                    '；'.join(item.get('match_reasons', [])[:2]) or '主题相关'
                ])

        return {
            'type': 'comparison',
            'title': '对比分析',
            'columns': ['比较维度', '主要表现', '分析结论'],
            'rows': rows,
        }

    def _extract_compare_years(self, understanding: Dict) -> List[int]:
        years = re.findall(r'(20\d{2})', str(understanding.get('original_question', '')))
        unique_years = []
        for year in years:
            y = int(year)
            if y not in unique_years:
                unique_years.append(y)
        return unique_years[:2]

    def _summarize_year_items(self, items: List[Dict], year: int) -> Dict:
        year_items = []
        for item in items:
            policy_year = self._extract_year_from_text(item['policy'].get('publish_date', ''))
            if policy_year == year:
                year_items.append(item)

        if not year_items:
            return {
                'sample_count': 0,
                'top_category': '无明显样本',
                'top_policy_type': '无明显样本',
                'top_target': '无明显样本',
                'focus_terms': [],
            }

        category_counter = Counter()
        policy_type_counter = Counter()
        target_counter = Counter()
        keyword_counter = Counter()
        for item in year_items:
            policy = item['policy']
            profile = item.get('profile', {})
            category_counter[policy.get('category', '未分类')] += 1
            for label in profile.get('policy_type', []):
                policy_type_counter[label] += 1
            for label in profile.get('target_groups', []):
                target_counter[label] += 1
            for keyword in self._extract_keywords(policy.get('name', ''))[:4]:
                keyword_counter[keyword] += 1

        return {
            'sample_count': len(year_items),
            'top_category': category_counter.most_common(1)[0][0] if category_counter else '未识别',
            'top_policy_type': policy_type_counter.most_common(1)[0][0] if policy_type_counter else '未识别',
            'top_target': target_counter.most_common(1)[0][0] if target_counter else '未识别',
            'focus_terms': [name for name, _ in keyword_counter.most_common(3)],
        }

    def _build_year_comparison_rows(self, top_items: List[Dict], compare_years: List[int]) -> List[List[str]]:
        left = self._summarize_year_items(top_items, compare_years[0])
        right = self._summarize_year_items(top_items, compare_years[1])
        if left.get('sample_count', 0) == 0 and right.get('sample_count', 0) == 0:
            return []
        return [
            ['样本数量', f"{left['sample_count']} 条", f"{right['sample_count']} 条"],
            ['主导类别', left['top_category'], right['top_category']],
            ['主导政策类型', left['top_policy_type'], right['top_policy_type']],
            ['重点覆盖对象', left['top_target'], right['top_target']],
            [
                '高频主题',
                '、'.join(left['focus_terms']) if left['focus_terms'] else '暂无明显主题',
                '、'.join(right['focus_terms']) if right['focus_terms'] else '暂无明显主题'
            ],
        ]

    def _extract_subsidy_amount(self, text: str) -> str:
        patterns = [
            r'每(?:亩|户|人|台|个)[^，。；\n]{0,12}补(?:贴|助)[^，。；\n]{0,18}?(\d+(?:\.\d+)?元)',
            r'补(?:贴|助)标准[^，。；\n]{0,20}?(\d+(?:\.\d+)?元)',
            r'补(?:贴|助)[^，。；\n]{0,12}?(\d+(?:\.\d+)?元/[^，。；\n]{1,6})',
            r'(\d+(?:\.\d+)?元/亩)',
            r'(\d+(?:\.\d+)?万元)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        return '以原文标准为准'

    def _extract_subsidy_period(self, text: str, publish_date) -> str:
        patterns = [
            r'(20\d{2}年[^，。；\n]{0,10}(?:前|前后|期间|全年|度))',
            r'((?:申报|实施|执行|截止)[^，。；\n]{0,16}(?:前|止|期间))',
            r'((?:截至|截止)20\d{2}年\d{1,2}月\d{1,2}日)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        return str(publish_date or '未知时间')

    def _extract_subsidy_conditions(self, text: str) -> List[str]:
        conditions = []
        normalized = text.replace('\n', ' ')
        patterns = [
            r'(申报对象[^。；]{0,50})',
            r'(补贴对象[^。；]{0,50})',
            r'(符合[^。；]{0,50})',
            r'(纳入[^。；]{0,50})',
            r'(按照[^。；]{0,50})',
            r'(需[^。；]{0,50})',
        ]
        for pattern in patterns:
            for match in re.finditer(pattern, normalized):
                value = match.group(1).strip(' ，；。')
                if value and value not in conditions:
                    conditions.append(value)
                if len(conditions) >= 3:
                    return conditions
        return conditions

    def _extract_subsidy_signals(self, policy: Dict) -> Dict:
        text = ' '.join([
            str(policy.get('name', '')),
            str(policy.get('summary', '')),
            str(policy.get('full_text', ''))[:6000],
        ])
        return {
            'amount': self._extract_subsidy_amount(text),
            'period': self._extract_subsidy_period(text, policy.get('publish_date', '未知时间')),
            'conditions': self._extract_subsidy_conditions(text),
        }

    def _build_subsidy_special_analysis(self, analytics: Dict, top_items: List[Dict]) -> Dict:
        subsidies = []
        for item in top_items[:5]:
            policy = item['policy']
            profile = item.get('profile', {})
            subsidy_signals = self._extract_subsidy_signals(policy)
            subsidies.append({
                'name': policy.get('name', '未命名补贴政策'),
                'amount': subsidy_signals.get('amount', '以原文标准为准'),
                'department': policy.get('issuing_org', '未知部门'),
                'target': '、'.join(profile.get('target_groups', [])[:3]) or '未识别对象',
                'period': subsidy_signals.get('period', str(policy.get('publish_date', '未知时间'))),
                'desc': '；'.join(item.get('match_reasons', [])[:3]) or analytics.get('conclusion', '当前补贴政策以重点对象扶持为主。'),
                'conditions': subsidy_signals.get('conditions') or [snippet.get('reason', '') for snippet in item.get('evidence', [])[:3] if snippet.get('reason')],
            })
        return {
            'type': 'subsidy',
            'title': '补贴清单',
            'subsidies': subsidies,
        }

    def _build_recommendation_special_analysis(self, understanding: Dict, analytics: Dict) -> Dict:
        role_map = {
            'farmer': '农户/种植养殖主体',
            'cooperative': '合作社/家庭农场',
            'enterprise': '企业/经营主体',
            'government': '基层政府/主管部门',
            'general': '普通咨询者',
        }
        top_targets = [item.get('name', '未识别') for item in analytics.get('target_group_distribution', [])[:3]]
        top_actions = [item.get('name', '未识别') for item in analytics.get('action_type_distribution', [])[:3]]
        focus_terms = analytics.get('focus_terms', [])[:4]
        user_role = role_map.get(understanding.get('user_role', 'general'), '普通咨询者')

        actions = [
            {
                'name': '先确认自身适用范围',
                'priority': '高优先级',
                'actor': user_role,
                'timeframe': '立即核对',
                'desc': '先判断自己是否属于当前政策重点覆盖对象，避免后续申报或执行方向偏离。',
                'steps': [f"重点关注对象：{'、'.join(top_targets) if top_targets else '当前样本未识别明确对象'}"]
            },
            {
                'name': '围绕重点动作准备材料',
                'priority': '中优先级',
                'actor': user_role,
                'timeframe': '近期1-2周',
                'desc': '结合当前政策高频动作类型，提前准备实施、申报或配套材料。',
                'steps': [f"重点动作：{'、'.join(top_actions) if top_actions else '补贴、建设、推广等通用动作'}"]
            },
            {
                'name': '继续追问关键执行条件',
                'priority': '持续关注',
                'actor': user_role,
                'timeframe': '下一步',
                'desc': analytics.get('conclusion', '建议进一步核对执行条件、时间节点和主管部门。'),
                'steps': [
                    f"围绕关键词继续细问：{'、'.join(focus_terms) if focus_terms else '申报条件、执行部门、补贴标准'}",
                    '补充确认申报条件、补贴标准、办理流程、时间节点'
                ]
            }
        ]
        return {
            'type': 'recommendation',
            'title': '建议动作',
            'actions': actions,
        }

    def _build_special_analysis(self, understanding: Dict, analytics: Dict, top_items: List[Dict]) -> Dict:
        intent = understanding.get('intent')
        if intent == 'policy_compare':
            return self._build_comparison_special_analysis(analytics, top_items, understanding)
        if intent == 'policy_subsidy':
            return self._build_subsidy_special_analysis(analytics, top_items)
        if intent == 'policy_recommendation':
            return self._build_recommendation_special_analysis(understanding, analytics)
        return {
            'type': 'general',
            'title': '通用分析',
            'items': self._analysis_insight_lines(top_items, understanding, analytics) if intent == 'policy_trend' else [],
        }

    def _plain_summary(self, intent: str, top_items: List[Dict], understanding: Dict, analytics: Dict = None) -> str:
        if not top_items:
            return '当前未检索到高相关政策。'
        titles = [item['policy'].get('name', '未知政策') for item in top_items[:3]]
        if analytics and analytics.get('conclusion'):
            return analytics.get('conclusion') + f" 核心证据政策包括：{'；'.join(titles)}。"
        if intent == 'policy_analysis':
            return f"系统基于知识图谱与正文混合检索，筛出 {len(top_items)} 条高相关政策。综合看，核心政策集中在：{'；'.join(titles)}。"
        return f"系统已锁定 {len(top_items)} 条高相关政策证据，优先建议关注：{'；'.join(titles)}。"

    def _build_timeline(self, policies: List[Dict]) -> List[Dict]:
        counts = Counter()
        for policy in policies:
            year = self._extract_year_from_text(policy.get('publish_date', ''))
            if year:
                counts[str(year)] += 1
        return [{'year': year, 'count': count} for year, count in sorted(counts.items())]

    def _build_followups(self, understanding: Dict) -> List[str]:
        keywords = understanding['keywords'][:2]
        topic = ''.join(keywords) if keywords else '该主题'
        return [
            f"把 {topic} 相关政策按年份做趋势对比",
            f"查看 {topic} 相关政策的发文机构分布",
            f"筛选 {topic} 相关政策中的补贴、任务与执行对象",
            '生成一份适合汇报展示的政策分析摘要',
        ]

    def _extract_year_from_text(self, text) -> int:
        match = re.search(r'(20\d{2})', str(text))
        return int(match.group(1)) if match else None

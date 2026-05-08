"""ResearchNexus 摘要生成模块。

提供基于 TF-IDF 的关键词提取和基于句子权重的自动摘要生成。
纯 Python 实现，不依赖第三方库。
"""

import math
import re
from collections import Counter
from typing import Dict, List, Optional, Set, Tuple

from research_nexus.extractor.text_processor import TextProcessor
from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)


class SummaryGenerator:
    """摘要生成器。

    使用 TF-IDF 算法提取关键词，基于句子权重生成自动摘要。

    Attributes:
        text_processor: 文本处理器实例。
    """

    def __init__(self) -> None:
        """初始化摘要生成器。"""
        self.text_processor = TextProcessor()

    def extract_keywords(
        self,
        text: str,
        top_n: int = 10,
        use_tfidf: bool = True,
    ) -> List[Tuple[str, float]]:
        """从文本中提取关键词。

        使用 TF-IDF 算法或简单词频统计提取关键词。

        Args:
            text: 输入文本。
            top_n: 返回的关键词数量，默认为 10。
            use_tfidf: 是否使用 TF-IDF 算法，默认为 True。

        Returns:
            关键词列表，每个元素为 (关键词, 权重) 元组，按权重降序排列。
        """
        if not text or len(text.strip()) < 20:
            return []

        cleaned = self.text_processor.clean_text(text)
        tokens = self.text_processor.tokenize(cleaned)
        filtered = self.text_processor.remove_stop_words(tokens)

        if not filtered:
            return []

        if use_tfidf:
            return self._tfidf_keywords(filtered, top_n)
        else:
            return self._frequency_keywords(filtered, top_n)

    def _frequency_keywords(
        self, tokens: List[str], top_n: int
    ) -> List[Tuple[str, float]]:
        """基于词频的关键词提取。

        Args:
            tokens: 分词结果列表。
            top_n: 返回的关键词数量。

        Returns:
            关键词列表。
        """
        freq = Counter(tokens)
        total = len(tokens)
        if total == 0:
            return []

        # 计算归一化频率
        keywords = [
            (word, count / total)
            for word, count in freq.most_common(top_n * 2)
            if len(word) > 1
        ]

        return keywords[:top_n]

    def _tfidf_keywords(
        self, tokens: List[str], top_n: int
    ) -> List[Tuple[str, float]]:
        """基于 TF-IDF 的关键词提取。

        由于是单文档场景，使用简化的 IDF 计算：
        - 将文档按段落分割为多个"虚拟文档"
        - 基于段落级别的文档频率计算 IDF

        Args:
            tokens: 分词结果列表。
            top_n: 返回的关键词数量。

        Returns:
            关键词列表。
        """
        # 将 tokens 按段落分组
        paragraphs = self.text_processor.extract_paragraphs(" ".join(tokens))

        if len(paragraphs) < 2:
            # 段落不足，回退到词频
            return self._frequency_keywords(tokens, top_n)

        # 计算每个段落的词频
        doc_freq: Dict[str, int] = Counter()
        total_docs = len(paragraphs)

        for para in paragraphs:
            para_tokens = set(self.text_processor.tokenize(para))
            for token in para_tokens:
                doc_freq[token] += 1

        # 计算 TF-IDF
        token_freq = Counter(tokens)
        total_tokens = len(tokens)
        tfidf_scores: Dict[str, float] = {}

        for token, tf_count in token_freq.items():
            if len(token) <= 1:
                continue
            tf = tf_count / total_tokens
            df = doc_freq.get(token, 1)
            idf = math.log((total_docs + 1) / (df + 1)) + 1
            tfidf_scores[token] = tf * idf

        # 排序并返回 top_n
        sorted_keywords = sorted(
            tfidf_scores.items(), key=lambda x: x[1], reverse=True
        )
        return sorted_keywords[:top_n]

    def generate_summary(
        self,
        text: str,
        max_sentences: int = 5,
        min_sentence_length: int = 10,
    ) -> str:
        """生成文本摘要。

        基于句子权重（关键词密度 + 位置权重）选择最重要的句子。

        Args:
            text: 输入文本。
            max_sentences: 摘要最大句子数，默认为 5。
            min_sentence_length: 句子最小字符长度，默认为 10。

        Returns:
            生成的摘要文本。
        """
        if not text or len(text.strip()) < 50:
            return text or ""

        cleaned = self.text_processor.clean_text(text)
        sentences = self.text_processor.split_sentences(cleaned)

        if len(sentences) <= max_sentences:
            return cleaned

        # 提取关键词
        keywords = self.extract_keywords(cleaned, top_n=20)
        keyword_set = {kw for kw, _ in keywords}
        keyword_weights = {kw: weight for kw, weight in keywords}

        # 计算句子权重
        sentence_scores: List[Tuple[int, float]] = []
        for idx, sentence in enumerate(sentences):
            if len(sentence) < min_sentence_length:
                continue

            score = self._calculate_sentence_score(
                sentence, idx, len(sentences), keyword_set, keyword_weights
            )
            sentence_scores.append((idx, score))

        # 选择得分最高的句子
        sentence_scores.sort(key=lambda x: x[1], reverse=True)
        top_indices = sorted(
            [idx for idx, _ in sentence_scores[:max_sentences]]
        )

        summary = " ".join(sentences[idx] for idx in top_indices)
        return summary

    def _calculate_sentence_score(
        self,
        sentence: str,
        position: int,
        total_sentences: int,
        keyword_set: Set[str],
        keyword_weights: Dict[str, float],
    ) -> float:
        """计算单个句子的权重分数。

        综合考虑关键词密度、句子位置和句子长度。

        Args:
            sentence: 句子文本。
            position: 句子在文档中的位置（从 0 开始）。
            total_sentences: 文档总句子数。
            keyword_set: 关键词集合。
            keyword_weights: 关键词权重字典。

        Returns:
            句子权重分数。
        """
        tokens = self.text_processor.tokenize(sentence)
        if not tokens:
            return 0.0

        # 1. 关键词密度分数
        keyword_hits = sum(1 for t in tokens if t in keyword_set)
        keyword_score = keyword_hits / len(tokens) if tokens else 0

        # 加权关键词分数
        weighted_score = sum(
            keyword_weights.get(t, 0) for t in tokens if t in keyword_weights
        )
        weighted_score = weighted_score / len(tokens) if tokens else 0

        # 2. 位置分数（首尾句子更重要）
        if total_sentences <= 1:
            position_score = 1.0
        else:
            normalized_pos = position / (total_sentences - 1)
            # 首句和尾句权重更高
            position_score = 1.0 - abs(normalized_pos - 0.0) * 0.5
            if normalized_pos < 0.2:
                position_score = 1.0
            elif normalized_pos > 0.8:
                position_score = 0.8

        # 3. 长度分数（适中的长度更好）
        sentence_len = len(sentence)
        if sentence_len < 20:
            length_score = 0.3
        elif sentence_len < 100:
            length_score = 0.8
        elif sentence_len < 200:
            length_score = 1.0
        else:
            length_score = 0.7

        # 综合评分
        total_score = (
            keyword_score * 0.4
            + weighted_score * 0.3
            + position_score * 0.2
            + length_score * 0.1
        )

        return total_score

    def generate_title(self, text: str, max_length: int = 50) -> str:
        """基于关键词生成简短标题。

        Args:
            text: 输入文本。
            max_length: 标题最大长度，默认为 50。

        Returns:
            生成的标题。
        """
        keywords = self.extract_keywords(text, top_n=5)
        if not keywords:
            cleaned = self.text_processor.clean_text(text)
            return cleaned[:max_length] + "..." if len(cleaned) > max_length else cleaned

        title_parts = [kw for kw, _ in keywords[:3]]
        title = " - ".join(title_parts)

        if len(title) > max_length:
            title = title[: max_length - 3] + "..."

        return title

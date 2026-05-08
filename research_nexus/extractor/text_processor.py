"""ResearchNexus 文本处理模块。

提供文本清洗、分词、标准化等文本处理功能。
"""

import re
import unicodedata
from typing import Dict, List, Optional, Set, Tuple


class TextProcessor:
    """文本处理器。

    提供文本清洗、分词、标准化等文本处理功能。
    支持中文和英文文本处理。
    """

    # 英文停用词表
    ENGLISH_STOP_WORDS: Set[str] = frozenset({
        "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
        "being", "have", "has", "had", "do", "does", "did", "will", "would",
        "could", "should", "may", "might", "shall", "can", "need", "dare",
        "ought", "used", "it", "its", "this", "that", "these", "those",
        "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you",
        "your", "yours", "yourself", "yourselves", "he", "him", "his",
        "himself", "she", "her", "hers", "herself", "itself", "they", "them",
        "their", "theirs", "themselves", "what", "which", "who", "whom",
        "when", "where", "why", "how", "all", "each", "every", "both", "few",
        "more", "most", "other", "some", "such", "no", "nor", "not", "only",
        "own", "same", "so", "than", "too", "very", "just", "because",
        "as", "until", "while", "about", "between", "through", "during",
        "before", "after", "above", "below", "up", "down", "out", "off",
        "over", "under", "again", "further", "then", "once", "here", "there",
        "if", "also", "into", "new", "one", "two", "three", "first", "last",
        "long", "great", "little", "own", "old", "right", "big", "high",
        "different", "small", "large", "next", "early", "young", "important",
        "use", "make", "like", "time", "way", "many", "well", "back",
        "even", "give", "us", "any", "work", "know", "take", "people",
    })

    # 中文停用词表
    CHINESE_STOP_WORDS: Set[str] = frozenset({
        "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都",
        "一", "一个", "上", "也", "很", "到", "说", "要", "去", "你",
        "会", "着", "没有", "看", "好", "自己", "这", "他", "她", "它",
        "们", "那", "些", "什么", "吗", "吧", "呢", "啊", "哦", "嗯",
        "把", "被", "让", "给", "从", "向", "对", "与", "但", "而",
        "或", "如果", "因为", "所以", "虽然", "但是", "不过", "然后",
        "可以", "已经", "还", "又", "再", "才", "只", "更", "最",
        "比", "等", "及", "其", "之", "中", "为", "以", "于", "来",
        "个", "里", "后", "时", "年", "得", "地", "能", "将", "这个",
        "那个", "这些", "那些", "没", "过", "下", "多", "么", "做",
        "用", "所", "如", "此", "种", "样", "当", "可", "会", "该",
    })

    def __init__(self) -> None:
        """初始化文本处理器。"""
        self.stop_words = self.ENGLISH_STOP_WORDS | self.CHINESE_STOP_WORDS

    def clean_text(self, text: str) -> str:
        """清洗文本内容。

        去除 HTML 标签、多余空白、特殊字符等。

        Args:
            text: 原始文本。

        Returns:
            清洗后的文本。
        """
        if not text:
            return ""

        # 去除 HTML 标签
        text = re.sub(r"<[^>]+>", "", text)

        # 去除 HTML 实体
        text = re.sub(r"&[a-zA-Z]+;", " ", text)
        text = re.sub(r"&#\d+;", " ", text)

        # 统一 Unicode 规范化
        text = unicodedata.normalize("NFKC", text)

        # 去除控制字符（保留换行和制表符）
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

        # 替换特殊空白字符为普通空格
        text = re.sub(r"[\u00a0\u2000-\u200b\u2028\u2029\u3000]", " ", text)

        # 去除 URL
        text = re.sub(r"https?://\S+", "", text)

        # 去除邮箱地址
        text = re.sub(r"\S+@\S+\.\S+", "", text)

        # 统一标点符号周围的空格
        text = re.sub(r"\s+([.,;:!?])", r"\1", text)
        text = re.sub(r"([.,;:!?])\s+", r"\1 ", text)

        # 合并多余空白
        text = re.sub(r" {2,}", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip()

    def tokenize(self, text: str) -> List[str]:
        """对文本进行分词。

        支持中文（按字符和简单规则分词）和英文（按空格分词）。

        Args:
            text: 输入文本。

        Returns:
            分词结果列表。
        """
        if not text:
            return []

        tokens: List[str] = []

        # 提取英文单词
        english_words = re.findall(r"[a-zA-Z][a-zA-Z'-]*[a-zA-Z]|[a-zA-Z]", text)
        tokens.extend(word.lower() for word in english_words if len(word) > 1)

        # 提取中文词汇（简单的二元/三元切分 + 单字）
        chinese_segments = re.findall(r"[\u4e00-\u9fff]+", text)
        for segment in chinese_segments:
            if len(segment) == 1:
                tokens.append(segment)
            elif len(segment) == 2:
                tokens.append(segment)
            else:
                # 二元切分
                for i in range(len(segment) - 1):
                    tokens.append(segment[i : i + 2])
                # 同时保留完整词
                if len(segment) <= 4:
                    tokens.append(segment)

        # 提取数字
        numbers = re.findall(r"\d+(?:\.\d+)?", text)
        tokens.extend(numbers)

        return tokens

    def remove_stop_words(self, tokens: List[str]) -> List[str]:
        """去除停用词。

        Args:
            tokens: 分词结果列表。

        Returns:
            去除停用词后的列表。
        """
        return [t for t in tokens if t.lower() not in self.stop_words and len(t) > 1]

    def split_sentences(self, text: str) -> List[str]:
        """将文本分割为句子。

        支持中文和英文句子分割。

        Args:
            text: 输入文本。

        Returns:
            句子列表。
        """
        if not text:
            return []

        # 按中英文句子终止符分割
        sentences = re.split(r"(?<=[。！？.!?])\s*", text)

        # 过滤空句子和过短句子
        result = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 5]

        return result

    def normalize_whitespace(self, text: str) -> str:
        """规范化文本中的空白字符。

        Args:
            text: 输入文本。

        Returns:
            规范化后的文本。
        """
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n[ \t]+", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def extract_paragraphs(self, text: str) -> List[str]:
        """从文本中提取段落。

        Args:
            text: 输入文本。

        Returns:
            段落列表。
        """
        if not text:
            return []

        paragraphs = re.split(r"\n\s*\n", text)
        return [p.strip() for p in paragraphs if p.strip() and len(p.strip()) > 10]

    def count_characters(self, text: str) -> int:
        """统计文本字符数（不含空白）。

        Args:
            text: 输入文本。

        Returns:
            字符数。
        """
        return len(re.sub(r"\s", "", text))

    def get_word_frequency(self, tokens: List[str]) -> Dict[str, int]:
        """统计词频。

        Args:
            tokens: 分词结果列表。

        Returns:
            词频字典。
        """
        freq: Dict[str, int] = {}
        for token in tokens:
            key = token.lower()
            freq[key] = freq.get(key, 0) + 1
        return freq

    def get_ngrams(self, tokens: List[str], n: int = 2) -> List[str]:
        """提取 n-gram。

        Args:
            tokens: 分词结果列表。
            n: n-gram 的 n 值，默认为 2。

        Returns:
            n-gram 列表。
        """
        if n < 1 or len(tokens) < n:
            return []
        return [" ".join(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]

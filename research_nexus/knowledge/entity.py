"""ResearchNexus 实体识别模块。

基于规则和词频的实体识别器，从文本中提取关键实体。
"""

import re
from collections import Counter
from typing import Dict, List, Optional, Set, Tuple

from research_nexus.extractor.text_processor import TextProcessor
from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)


class Entity:
    """实体数据结构。

    Attributes:
        name: 实体名称。
        entity_type: 实体类型。
        frequency: 出现频率。
        first_seen: 首次出现位置。
        contexts: 出现的上下文列表。
    """

    def __init__(
        self,
        name: str,
        entity_type: str = "unknown",
        frequency: int = 1,
        first_seen: int = 0,
    ) -> None:
        """初始化实体。

        Args:
            name: 实体名称。
            entity_type: 实体类型，默认为 'unknown'。
            frequency: 出现频率，默认为 1。
            first_seen: 首次出现位置，默认为 0。
        """
        self.name = name
        self.entity_type = entity_type
        self.frequency = frequency
        self.first_seen = first_seen
        self.contexts: List[str] = []

    def to_dict(self) -> Dict[str, object]:
        """将实体转换为字典。

        Returns:
            实体字典。
        """
        return {
            "name": self.name,
            "type": self.entity_type,
            "frequency": self.frequency,
            "first_seen": self.first_seen,
            "contexts": self.contexts[:5],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "Entity":
        """从字典创建实体。

        Args:
            data: 实体数据字典。

        Returns:
            Entity 实例。
        """
        entity = cls(
            name=data.get("name", ""),
            entity_type=data.get("type", "unknown"),
            frequency=data.get("frequency", 1),
            first_seen=data.get("first_seen", 0),
        )
        entity.contexts = data.get("contexts", [])
        return entity

    def __repr__(self) -> str:
        """返回实体的字符串表示。"""
        return f"Entity({self.name!r}, type={self.entity_type!r}, freq={self.frequency})"

    def __eq__(self, other: object) -> bool:
        """判断两个实体是否相同（基于名称和类型）。"""
        if not isinstance(other, Entity):
            return NotImplemented
        return self.name.lower() == other.name.lower()

    def __hash__(self) -> int:
        """返回实体的哈希值。"""
        return hash(self.name.lower())


class EntityRecognizer:
    """实体识别器。

    基于规则和词频从文本中提取关键实体。
    支持多种实体类型的识别。

    Attributes:
        text_processor: 文本处理器实例。
        min_frequency: 实体最小出现频率。
        max_entities: 最大实体数量。
    """

    # 实体类型识别规则
    ENTITY_PATTERNS: Dict[str, List[str]] = {
        "url": [r"https?://\S+"],
        "email": [r"\S+@\S+\.\S+"],
        "version": [r"\bv?\d+\.\d+(?:\.\d+)*(?:-[a-zA-Z0-9.]+)?\b"],
        "file_path": [r"(?:/[\w.-]+){2,}"],
        "hashtag": [r"#\w+"],
        "mention": [r"@\w+"],
    }

    # 技术术语模式
    TECH_PATTERNS: List[str] = [
        r"(?:Python|Java|JavaScript|TypeScript|Go|Rust|C\+\+|Ruby|PHP|Swift|Kotlin)",
        r"(?:TensorFlow|PyTorch|Keras|scikit-learn|OpenCV|Pandas|NumPy)",
        r"(?:Docker|Kubernetes|AWS|Azure|GCP|Linux|Unix|Windows)",
        r"(?:REST|GraphQL|gRPC|WebSocket|HTTP|HTTPS|TCP|UDP)",
        r"(?:React|Vue|Angular|Django|Flask|Spring|Express|Next\.js)",
        r"(?:PostgreSQL|MySQL|MongoDB|Redis|Elasticsearch|SQLite)",
        r"(?:Git|GitHub|GitLab|CI/CD|DevOps|Agile|Scrum)",
        r"(?:API|SDK|CLI|GUI|IDE|ORM|JSON|XML|YAML|CSV)",
        r"(?:AI|ML|NLP|CV|LLM|GPT|BERT|Transformer|neural network)",
    ]

    def __init__(
        self,
        min_frequency: int = 2,
        max_entities: int = 100,
    ) -> None:
        """初始化实体识别器。

        Args:
            min_frequency: 实体最小出现频率，默认为 2。
            max_entities: 最大实体数量，默认为 100。
        """
        self.text_processor = TextProcessor()
        self.min_frequency = min_frequency
        self.max_entities = max_entities

    def recognize(self, text: str) -> List[Entity]:
        """从文本中识别实体。

        Args:
            text: 输入文本。

        Returns:
            识别到的实体列表，按频率降序排列。
        """
        if not text or len(text.strip()) < 20:
            return []

        entities: Dict[str, Entity] = {}

        # 1. 基于模式匹配识别结构化实体
        pattern_entities = self._recognize_patterns(text)
        for entity in pattern_entities:
            key = f"{entity.entity_type}:{entity.name.lower()}"
            if key in entities:
                entities[key].frequency += entity.frequency
            else:
                entities[key] = entity

        # 2. 基于词频识别关键词实体
        keyword_entities = self._recognize_keywords(text)
        for entity in keyword_entities:
            key = f"keyword:{entity.name.lower()}"
            if key in entities:
                entities[key].frequency += entity.frequency
            else:
                entities[key] = entity

        # 3. 基于技术术语模式识别
        tech_entities = self._recognize_tech_terms(text)
        for entity in tech_entities:
            key = f"tech:{entity.name.lower()}"
            if key in entities:
                entities[key].frequency += entity.frequency
                entities[key].entity_type = "tech"
            else:
                entities[key] = entity

        # 过滤低频实体并排序
        filtered = [
            e for e in entities.values()
            if e.frequency >= self.min_frequency
        ]
        filtered.sort(key=lambda e: e.frequency, reverse=True)

        result = filtered[: self.max_entities]
        logger.info(
            "实体识别完成: 共识别 %d 个实体（从 %d 个候选中）",
            len(result),
            len(entities),
        )
        return result

    def _recognize_patterns(self, text: str) -> List[Entity]:
        """基于正则模式识别结构化实体。

        Args:
            text: 输入文本。

        Returns:
            识别到的实体列表。
        """
        entities: List[Entity] = []

        for entity_type, patterns in self.ENTITY_PATTERNS.items():
            for pattern in patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                for match in matches:
                    entity = Entity(
                        name=match.strip(),
                        entity_type=entity_type,
                        frequency=1,
                    )
                    entities.append(entity)

        return entities

    def _recognize_keywords(self, text: str) -> List[Entity]:
        """基于词频识别关键词实体。

        Args:
            text: 输入文本。

        Returns:
            识别到的实体列表。
        """
        cleaned = self.text_processor.clean_text(text)
        tokens = self.text_processor.tokenize(cleaned)
        filtered = self.text_processor.remove_stop_words(tokens)

        if not filtered:
            return []

        freq = Counter(filtered)
        entities: List[Entity] = []

        for word, count in freq.most_common(self.max_entities * 2):
            if count >= self.min_frequency and len(word) > 1:
                entity = Entity(
                    name=word,
                    entity_type="keyword",
                    frequency=count,
                )
                entities.append(entity)

        return entities

    def _recognize_tech_terms(self, text: str) -> List[Entity]:
        """基于技术术语模式识别实体。

        Args:
            text: 输入文本。

        Returns:
            识别到的实体列表。
        """
        entities: List[Entity] = []

        for pattern in self.TECH_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                entity = Entity(
                    name=match.strip(),
                    entity_type="tech",
                    frequency=1,
                )
                entities.append(entity)

        return entities

    def find_relations(
        self, entities: List[Entity], text: str, window_size: int = 3
    ) -> List[Tuple[str, str, str]]:
        """基于共现关系推断实体间的关系。

        Args:
            entities: 实体列表。
            text: 原始文本。
            window_size: 共现窗口大小（句子数），默认为 3。

        Returns:
            关系列表，每个元素为 (实体1, 关系类型, 实体2) 元组。
        """
        if not entities or len(entities) < 2:
            return []

        sentences = self.text_processor.split_sentences(text)
        relations: List[Tuple[str, str, str]] = []
        seen: Set[Tuple[str, str, str]] = set()

        entity_names = {e.name.lower() for e in entities}

        # 在每个句子中查找共现实体
        for i, sentence in enumerate(sentences):
            sentence_lower = sentence.lower()
            found_in_sentence: List[str] = []

            for entity in entities:
                if entity.name.lower() in sentence_lower:
                    found_in_sentence.append(entity.name)

            # 同一句子中的实体建立关联
            for j in range(len(found_in_sentence)):
                for k in range(j + 1, len(found_in_sentence)):
                    e1, e2 = found_in_sentence[j], found_in_sentence[k]
                    relation_key = (e1.lower(), "co_occurrence", e2.lower())
                    reverse_key = (e2.lower(), "co_occurrence", e1.lower())

                    if relation_key not in seen and reverse_key not in seen:
                        relations.append((e1, "co_occurrence", e2))
                        seen.add(relation_key)

            # 窗口内的句子间也建立关联
            if i > 0:
                prev_sentence = sentences[i - 1].lower()
                for entity in entities:
                    if entity.name.lower() in prev_sentence and entity.name.lower() not in sentence_lower:
                        for found in found_in_sentence:
                            relation_key = (entity.name.lower(), "near_co_occurrence", found.lower())
                            if relation_key not in seen:
                                relations.append((entity.name, "near_co_occurrence", found))
                                seen.add(relation_key)

        logger.info("关系推断完成: 共发现 %d 条关系", len(relations))
        return relations

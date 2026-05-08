"""ResearchNexus 知识图谱构建模块。

基于提取的实体和关系构建知识图谱，支持图遍历和可视化。
"""

import json
from collections import defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple

from research_nexus.knowledge.entity import Entity, EntityRecognizer
from research_nexus.utils.helpers import generate_timestamp, safe_json_dump, safe_json_load
from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)


class KnowledgeGraph:
    """知识图谱。

    基于实体和关系构建的有向图结构，支持图遍历、查询和序列化。

    Attributes:
        entities: 实体字典，键为实体名称。
        relations: 关系列表。
        adjacency: 邻接表。
        created_at: 图创建时间。
        updated_at: 图最后更新时间。
    """

    def __init__(self) -> None:
        """初始化知识图谱。"""
        self.entities: Dict[str, Entity] = {}
        self.relations: List[Tuple[str, str, str]] = []
        self.adjacency: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
        self.created_at: str = generate_timestamp()
        self.updated_at: str = self.created_at

    def add_entity(self, entity: Entity) -> None:
        """添加实体到图谱。

        Args:
            entity: 要添加的实体。
        """
        key = entity.name.lower()
        if key in self.entities:
            self.entities[key].frequency += entity.frequency
        else:
            self.entities[key] = entity
        self.updated_at = generate_timestamp()

    def add_relation(self, source: str, relation_type: str, target: str) -> None:
        """添加关系到图谱。

        Args:
            source: 源实体名称。
            relation_type: 关系类型。
            target: 目标实体名称。
        """
        relation = (source, relation_type, target)
        if relation not in self.relations:
            self.relations.append(relation)
            self.adjacency[source.lower()].append((relation_type, target.lower()))
            self.updated_at = generate_timestamp()

    def build_from_text(
        self,
        text: str,
        min_frequency: int = 2,
        max_entities: int = 100,
    ) -> None:
        """从文本构建知识图谱。

        自动识别实体、推断关系并构建图谱。

        Args:
            text: 输入文本。
            min_frequency: 实体最小频率，默认为 2。
            max_entities: 最大实体数，默认为 100。
        """
        recognizer = EntityRecognizer(
            min_frequency=min_frequency,
            max_entities=max_entities,
        )

        # 识别实体
        entities = recognizer.recognize(text)
        for entity in entities:
            self.add_entity(entity)

        # 推断关系
        relations = recognizer.find_relations(entities, text)
        for source, rel_type, target in relations:
            self.add_relation(source, rel_type, target)

        logger.info(
            "知识图谱构建完成: %d 个实体, %d 条关系",
            len(self.entities),
            len(self.relations),
        )

    def build_from_texts(
        self,
        texts: List[str],
        min_frequency: int = 2,
        max_entities: int = 100,
    ) -> None:
        """从多个文本构建知识图谱。

        Args:
            texts: 文本列表。
            min_frequency: 实体最小频率，默认为 2。
            max_entities: 最大实体数，默认为 100。
        """
        for i, text in enumerate(texts):
            logger.info("处理第 %d/%d 个文本...", i + 1, len(texts))
            self.build_from_text(text, min_frequency, max_entities)

    def get_entity(self, name: str) -> Optional[Entity]:
        """获取指定名称的实体。

        Args:
            name: 实体名称。

        Returns:
            Entity 实例，不存在返回 None。
        """
        return self.entities.get(name.lower())

    def get_neighbors(self, entity_name: str) -> List[Tuple[str, str]]:
        """获取实体的邻居节点。

        Args:
            entity_name: 实体名称。

        Returns:
            邻居列表，每个元素为 (关系类型, 目标实体名称) 元组。
        """
        return self.adjacency.get(entity_name.lower(), [])

    def get_related_entities(
        self, entity_name: str, max_depth: int = 1
    ) -> Set[str]:
        """获取与指定实体相关的所有实体。

        Args:
            entity_name: 实体名称。
            max_depth: 搜索深度，默认为 1。

        Returns:
            相关实体名称集合。
        """
        related: Set[str] = set()
        queue: List[Tuple[str, int]] = [(entity_name.lower(), 0)]
        visited: Set[str] = set()

        while queue:
            current, depth = queue.pop(0)
            if current in visited or depth > max_depth:
                continue
            visited.add(current)

            for _, neighbor in self.adjacency.get(current, []):
                related.add(neighbor)
                if depth < max_depth:
                    queue.append((neighbor, depth + 1))

        return related

    def find_path(
        self, source: str, target: str, max_depth: int = 5
    ) -> Optional[List[str]]:
        """查找两个实体之间的最短路径。

        使用广度优先搜索。

        Args:
            source: 源实体名称。
            target: 目标实体名称。
            max_depth: 最大搜索深度，默认为 5。

        Returns:
            路径列表（实体名称序列），找不到返回 None。
        """
        source_key = source.lower()
        target_key = target.lower()

        if source_key not in self.entities or target_key not in self.entities:
            return None

        if source_key == target_key:
            return [source]

        queue: List[Tuple[str, List[str]]] = [(source_key, [source])]
        visited: Set[str] = {source_key}

        while queue:
            current, path = queue.pop(0)
            if len(path) > max_depth:
                continue

            for _, neighbor in self.adjacency.get(current, []):
                if neighbor == target_key:
                    return path + [self._get_original_name(neighbor)]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [self._get_original_name(neighbor)]))

        return None

    def _get_original_name(self, key: str) -> str:
        """获取实体的原始名称（保持大小写）。

        Args:
            key: 实体的小写键名。

        Returns:
            原始实体名称。
        """
        entity = self.entities.get(key)
        return entity.name if entity else key

    def get_stats(self) -> Dict[str, Any]:
        """获取知识图谱统计信息。

        Returns:
            统计信息字典。
        """
        entity_types: Dict[str, int] = defaultdict(int)
        for entity in self.entities.values():
            entity_types[entity.entity_type] += 1

        relation_types: Dict[str, int] = defaultdict(int)
        for _, rel_type, _ in self.relations:
            relation_types[rel_type] += 1

        return {
            "total_entities": len(self.entities),
            "total_relations": len(self.relations),
            "entity_types": dict(entity_types),
            "relation_types": dict(relation_types),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    def to_dict(self) -> Dict[str, Any]:
        """将知识图谱序列化为字典。

        Returns:
            图谱数据字典。
        """
        return {
            "stats": self.get_stats(),
            "entities": {
                key: entity.to_dict()
                for key, entity in self.entities.items()
            },
            "relations": [
                {"source": s, "type": t, "target": g}
                for s, t, g in self.relations
            ],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KnowledgeGraph":
        """从字典反序列化知识图谱。

        Args:
            data: 图谱数据字典。

        Returns:
            KnowledgeGraph 实例。
        """
        graph = cls()
        graph.created_at = data.get("stats", {}).get("created_at", generate_timestamp())
        graph.updated_at = data.get("stats", {}).get("updated_at", generate_timestamp())

        for key, entity_data in data.get("entities", {}).items():
            entity = Entity.from_dict(entity_data)
            graph.entities[key] = entity

        for rel in data.get("relations", []):
            source = rel.get("source", "")
            rel_type = rel.get("type", "")
            target = rel.get("target", "")
            graph.relations.append((source, rel_type, target))
            graph.adjacency[source.lower()].append((rel_type, target.lower()))

        return graph

    def display_text(self) -> str:
        """生成知识图谱的文本表示。

        Returns:
            格式化的图谱文本。
        """
        lines = ["知识图谱", "=" * 50]
        stats = self.get_stats()
        lines.append(f"实体总数: {stats['total_entities']}")
        lines.append(f"关系总数: {stats['total_relations']}")

        if stats["entity_types"]:
            lines.append("\n实体类型分布:")
            for etype, count in sorted(
                stats["entity_types"].items(), key=lambda x: x[1], reverse=True
            ):
                lines.append(f"  {etype}: {count}")

        lines.append("\n核心实体 (按频率排序):")
        sorted_entities = sorted(
            self.entities.values(), key=lambda e: e.frequency, reverse=True
        )
        for entity in sorted_entities[:20]:
            neighbors = self.get_neighbors(entity.name)
            lines.append(
                f"  [{entity.entity_type}] {entity.name} "
                f"(频率: {entity.frequency}, 关联: {len(neighbors)})"
            )

        if self.relations:
            lines.append(f"\n关系列表 (前 20 条):")
            for source, rel_type, target in self.relations[:20]:
                lines.append(f"  {source} --[{rel_type}]--> {target}")

        return "\n".join(lines)

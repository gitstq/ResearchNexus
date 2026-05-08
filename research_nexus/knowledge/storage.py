"""ResearchNexus 知识存储管理模块。

管理知识图谱的持久化存储，支持 JSON 格式的保存和加载。
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

from research_nexus.knowledge.graph import KnowledgeGraph
from research_nexus.utils.helpers import ensure_directory, safe_json_dump, safe_json_load
from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)


class KnowledgeStorage:
    """知识存储管理器。

    负责知识图谱的持久化存储和检索。

    Attributes:
        storage_dir: 存储目录路径。
    """

    def __init__(self, storage_dir: Optional[str] = None) -> None:
        """初始化知识存储管理器。

        Args:
            storage_dir: 存储目录路径。如果为 None，使用默认路径。
        """
        if storage_dir:
            self.storage_dir = Path(storage_dir)
        else:
            self.storage_dir = Path.home() / ".research_nexus" / "knowledge"
        ensure_directory(self.storage_dir)

    def save_graph(self, graph: KnowledgeGraph, name: str) -> bool:
        """保存知识图谱到文件。

        Args:
            graph: 知识图谱实例。
            name: 图谱名称（用作文件名）。

        Returns:
            保存成功返回 True，失败返回 False。
        """
        filename = self._sanitize_filename(name)
        filepath = self.storage_dir / f"{filename}.json"

        data = graph.to_dict()
        success = safe_json_dump(data, filepath)

        if success:
            logger.info("知识图谱已保存: %s", filepath)
        else:
            logger.error("知识图谱保存失败: %s", filepath)

        return success

    def load_graph(self, name: str) -> Optional[KnowledgeGraph]:
        """从文件加载知识图谱。

        Args:
            name: 图谱名称。

        Returns:
            KnowledgeGraph 实例，加载失败返回 None。
        """
        filename = self._sanitize_filename(name)
        filepath = self.storage_dir / f"{filename}.json"

        if not filepath.exists():
            logger.warning("知识图谱文件不存在: %s", filepath)
            return None

        data = safe_json_load(filepath)
        if data is None:
            logger.error("知识图谱加载失败: %s", filepath)
            return None

        graph = KnowledgeGraph.from_dict(data)
        logger.info("知识图谱已加载: %s", filepath)
        return graph

    def delete_graph(self, name: str) -> bool:
        """删除知识图谱文件。

        Args:
            name: 图谱名称。

        Returns:
            删除成功返回 True，失败返回 False。
        """
        filename = self._sanitize_filename(name)
        filepath = self.storage_dir / f"{filename}.json"

        if not filepath.exists():
            logger.warning("知识图谱文件不存在: %s", filepath)
            return False

        try:
            filepath.unlink()
            logger.info("知识图谱已删除: %s", filepath)
            return True
        except IOError as e:
            logger.error("删除知识图谱失败: %s", e)
            return False

    def list_graphs(self) -> List[Dict[str, object]]:
        """列出所有已保存的知识图谱。

        Returns:
            图谱信息列表，每个元素包含 'name', 'path', 'size' 字段。
        """
        graphs: List[Dict[str, object]] = []

        for filepath in sorted(self.storage_dir.glob("*.json")):
            data = safe_json_load(filepath)
            stats = data.get("stats", {}) if data else {}

            graphs.append({
                "name": filepath.stem,
                "path": str(filepath),
                "size": filepath.stat().st_size if filepath.exists() else 0,
                "entities": stats.get("total_entities", 0),
                "relations": stats.get("total_relations", 0),
                "updated_at": stats.get("updated_at", ""),
            })

        return graphs

    def graph_exists(self, name: str) -> bool:
        """检查知识图谱是否存在。

        Args:
            name: 图谱名称。

        Returns:
            存在返回 True，否则返回 False。
        """
        filename = self._sanitize_filename(name)
        filepath = self.storage_dir / f"{filename}.json"
        return filepath.exists()

    def export_graph_json(self, graph: KnowledgeGraph, filepath: str) -> bool:
        """将知识图谱导出为 JSON 文件。

        Args:
            graph: 知识图谱实例。
            filepath: 导出文件路径。

        Returns:
            导出成功返回 True，失败返回 False。
        """
        data = graph.to_dict()
        success = safe_json_dump(data, filepath)

        if success:
            logger.info("知识图谱已导出: %s", filepath)
        else:
            logger.error("知识图谱导出失败: %s", filepath)

        return success

    def _sanitize_filename(self, name: str) -> str:
        """将名称转换为安全的文件名。

        Args:
            name: 原始名称。

        Returns:
            安全的文件名字符串。
        """
        import re
        safe_name = re.sub(r"[^\w\-]", "_", name)
        safe_name = re.sub(r"_+", "_", safe_name).strip("_")
        return safe_name or "default"

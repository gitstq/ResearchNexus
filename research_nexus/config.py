"""ResearchNexus 配置管理模块。

管理应用的全局配置，包括数据目录、搜索设置、缓存策略等。
"""

import json
from pathlib import Path
from typing import Any, Dict, Optional

from research_nexus.utils.helpers import ensure_directory, safe_json_dump, safe_json_load
from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)

# 默认配置
DEFAULT_CONFIG: Dict[str, Any] = {
    "version": "1.0.0",
    "data_dir": "~/.research_nexus",
    "cache_dir": "~/.research_nexus/cache",
    "projects_dir": "~/.research_nexus/projects",
    "knowledge_dir": "~/.research_nexus/knowledge",
    "search": {
        "max_results": 10,
        "timeout": 30,
        "cache_enabled": True,
        "cache_ttl": 3600,
        "default_sources": ["web", "arxiv", "github"],
    },
    "extractor": {
        "max_content_length": 100000,
        "min_text_length": 50,
    },
    "knowledge": {
        "min_entity_freq": 2,
        "max_entities": 100,
        "co_occurrence_window": 3,
    },
    "report": {
        "default_format": "markdown",
        "include_knowledge_graph": True,
    },
}


class Config:
    """ResearchNexus 配置管理器。

    负责加载、保存和管理应用配置。配置文件存储在用户主目录下。

    Attributes:
        config_path: 配置文件的路径。
        data: 当前配置字典。
    """

    def __init__(self, config_path: Optional[str] = None) -> None:
        """初始化配置管理器。

        Args:
            config_path: 自定义配置文件路径。如果为 None，使用默认路径。
        """
        if config_path:
            self.config_path = Path(config_path)
        else:
            self.config_path = Path.home() / ".research_nexus" / "config.json"
        self.data: Dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        """从文件加载配置。如果文件不存在，使用默认配置并保存。"""
        if self.config_path.exists():
            loaded = safe_json_load(self.config_path)
            if loaded is not None:
                self.data = self._merge_defaults(loaded)
                logger.info("配置已从 %s 加载", self.config_path)
            else:
                self.data = DEFAULT_CONFIG.copy()
                self.save()
                logger.info("配置文件损坏，已使用默认配置重置")
        else:
            self.data = DEFAULT_CONFIG.copy()
            self.save()
            logger.info("已创建默认配置文件 %s", self.config_path)

    def _merge_defaults(self, loaded: Dict[str, Any]) -> Dict[str, Any]:
        """将加载的配置与默认配置合并，确保所有字段都存在。

        Args:
            loaded: 从文件加载的配置字典。

        Returns:
            合并后的完整配置字典。
        """
        result = DEFAULT_CONFIG.copy()
        for key, value in loaded.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = {**result[key], **value}
            else:
                result[key] = value
        return result

    def save(self) -> bool:
        """将当前配置保存到文件。

        Returns:
            保存成功返回 True，失败返回 False。
        """
        ensure_directory(self.config_path.parent)
        success = safe_json_dump(self.data, self.config_path)
        if success:
            logger.info("配置已保存到 %s", self.config_path)
        else:
            logger.error("配置保存失败")
        return success

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值，支持点号分隔的嵌套键。

        Args:
            key: 配置键，支持嵌套路径如 'search.max_results'。
            default: 键不存在时的默认值。

        Returns:
            配置值或默认值。
        """
        keys = key.split(".")
        value: Any = self.data
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any) -> None:
        """设置配置值，支持点号分隔的嵌套键。

        Args:
            key: 配置键，支持嵌套路径如 'search.max_results'。
            value: 要设置的值。
        """
        keys = key.split(".")
        data = self.data
        for k in keys[:-1]:
            if k not in data or not isinstance(data[k], dict):
                data[k] = {}
            data = data[k]
        data[keys[-1]] = value
        logger.debug("配置已更新: %s = %s", key, value)

    def get_data_dir(self) -> Path:
        """获取数据目录路径。

        Returns:
            数据目录的 Path 对象。
        """
        return Path(self.get("data_dir", "~/.research_nexus")).expanduser()

    def get_cache_dir(self) -> Path:
        """获取缓存目录路径。

        Returns:
            缓存目录的 Path 对象。
        """
        return Path(self.get("cache_dir", "~/.research_nexus/cache")).expanduser()

    def get_projects_dir(self) -> Path:
        """获取项目目录路径。

        Returns:
            项目目录的 Path 对象。
        """
        return Path(self.get("projects_dir", "~/.research_nexus/projects")).expanduser()

    def get_knowledge_dir(self) -> Path:
        """获取知识库目录路径。

        Returns:
            知识库目录的 Path 对象。
        """
        return Path(self.get("knowledge_dir", "~/.research_nexus/knowledge")).expanduser()

    def ensure_dirs(self) -> None:
        """确保所有必要的数据目录都已创建。"""
        for dir_path in [
            self.get_data_dir(),
            self.get_cache_dir(),
            self.get_projects_dir(),
            self.get_knowledge_dir(),
        ]:
            ensure_directory(dir_path)
        logger.info("所有数据目录已就绪")

    def to_dict(self) -> Dict[str, Any]:
        """返回配置的字典副本。

        Returns:
            配置字典的深拷贝。
        """
        return json.loads(json.dumps(self.data))

    def display(self) -> str:
        """生成配置的可读字符串表示。

        Returns:
            格式化的配置信息字符串。
        """
        lines = ["ResearchNexus 配置", "=" * 40]
        lines.append(f"配置文件: {self.config_path}")
        lines.append(f"版本: {self.get('version')}")
        lines.append(f"数据目录: {self.get_data_dir()}")
        lines.append(f"缓存目录: {self.get_cache_dir()}")
        lines.append(f"项目目录: {self.get_projects_dir()}")
        lines.append(f"知识库目录: {self.get_knowledge_dir()}")
        lines.append("")
        lines.append("搜索设置:")
        lines.append(f"  最大结果数: {self.get('search.max_results')}")
        lines.append(f"  请求超时: {self.get('search.timeout')}s")
        lines.append(f"  缓存启用: {self.get('search.cache_enabled')}")
        lines.append(f"  默认源: {', '.join(self.get('search.default_sources', []))}")
        lines.append("")
        lines.append("报告设置:")
        lines.append(f"  默认格式: {self.get('report.default_format')}")
        lines.append(f"  包含知识图谱: {self.get('report.include_knowledge_graph')}")
        return "\n".join(lines)

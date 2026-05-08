"""ResearchNexus 搜索引擎基类模块。

定义搜索引擎的统一接口和搜索结果数据结构。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class SearchResult:
    """统一的搜索结果数据结构。

    Attributes:
        title: 结果标题。
        url: 结果链接。
        snippet: 结果摘要/描述。
        source: 搜索来源标识（如 'web', 'arxiv', 'github'）。
        score: 结果相关度评分（0-1），越高越相关。
        metadata: 额外的元数据字典。
        fetched_at: 结果获取时间。
        content: 提取的完整内容（可选）。
    """

    title: str
    url: str
    snippet: str
    source: str = "unknown"
    score: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    fetched_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    content: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """将搜索结果转换为字典。

        Returns:
            包含所有字段的字典。
        """
        return {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
            "source": self.source,
            "score": self.score,
            "metadata": self.metadata,
            "fetched_at": self.fetched_at,
            "content": self.content,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SearchResult":
        """从字典创建搜索结果。

        Args:
            data: 包含搜索结果数据的字典。

        Returns:
            SearchResult 实例。
        """
        return cls(
            title=data.get("title", ""),
            url=data.get("url", ""),
            snippet=data.get("snippet", ""),
            source=data.get("source", "unknown"),
            score=data.get("score", 0.0),
            metadata=data.get("metadata", {}),
            fetched_at=data.get("fetched_at", datetime.now().isoformat(timespec="seconds")),
            content=data.get("content"),
        )

    def __str__(self) -> str:
        """返回搜索结果的简洁字符串表示。"""
        return f"[{self.source}] {self.title}\n  {self.url}\n  {self.snippet}"


class BaseSearchEngine(ABC):
    """搜索引擎基类。

    所有搜索引擎实现都必须继承此类并实现 search 方法。

    Attributes:
        name: 引擎名称标识。
        timeout: 请求超时时间（秒）。
    """

    def __init__(self, timeout: int = 30) -> None:
        """初始化搜索引擎。

        Args:
            timeout: 请求超时时间（秒），默认为 30。
        """
        self.name: str = "base"
        self.timeout: int = timeout

    @abstractmethod
    def search(self, query: str, max_results: int = 10) -> List[SearchResult]:
        """执行搜索查询。

        Args:
            query: 搜索查询字符串。
            max_results: 最大返回结果数，默认为 10。

        Returns:
            SearchResult 列表。
        """
        raise NotImplementedError

    def normalize_query(self, query: str) -> str:
        """规范化搜索查询字符串。

        Args:
            query: 原始查询字符串。

        Returns:
            规范化后的查询字符串。
        """
        return query.strip()

    def validate_query(self, query: str) -> bool:
        """验证查询字符串是否有效。

        Args:
            query: 查询字符串。

        Returns:
            查询有效返回 True，否则返回 False。
        """
        if not query or not query.strip():
            return False
        if len(query.strip()) < 2:
            return False
        return True

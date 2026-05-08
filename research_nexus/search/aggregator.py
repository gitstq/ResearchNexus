"""ResearchNexus 搜索聚合器模块。

聚合多个搜索引擎的结果，进行去重、排序和缓存。
"""

import hashlib
import json
from pathlib import Path
from typing import Dict, List, Optional, Set

from research_nexus.search.base import BaseSearchEngine, SearchResult
from research_nexus.search.web_search import WebSearchEngine
from research_nexus.search.arxiv_search import ArxivSearchEngine
from research_nexus.search.github_search import GitHubSearchEngine
from research_nexus.utils.helpers import ensure_directory, generate_timestamp, normalize_url
from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)


class SearchAggregator:
    """搜索聚合器。

    聚合多个搜索引擎的结果，提供去重、排序和缓存功能。

    Attributes:
        engines: 已注册的搜索引擎字典。
        cache_dir: 缓存目录路径。
        cache_enabled: 是否启用缓存。
        cache_ttl: 缓存有效期（秒）。
    """

    def __init__(
        self,
        cache_dir: Optional[str] = None,
        cache_enabled: bool = True,
        cache_ttl: int = 3600,
        timeout: int = 30,
    ) -> None:
        """初始化搜索聚合器。

        Args:
            cache_dir: 缓存目录路径。如果为 None，使用默认路径。
            cache_enabled: 是否启用缓存，默认为 True。
            cache_ttl: 缓存有效期（秒），默认为 3600。
            timeout: 搜索请求超时时间（秒），默认为 30。
        """
        self.engines: Dict[str, BaseSearchEngine] = {}
        self.cache_dir = Path(cache_dir) if cache_dir else Path.home() / ".research_nexus" / "cache"
        self.cache_enabled = cache_enabled
        self.cache_ttl = cache_ttl

        # 注册默认搜索引擎
        self.register_engine("web", WebSearchEngine(timeout=timeout))
        self.register_engine("arxiv", ArxivSearchEngine(timeout=timeout))
        self.register_engine("github", GitHubSearchEngine(timeout=timeout))

        if self.cache_enabled:
            ensure_directory(self.cache_dir)

    def register_engine(self, name: str, engine: BaseSearchEngine) -> None:
        """注册搜索引擎。

        Args:
            name: 引擎名称标识。
            engine: 搜索引擎实例。
        """
        self.engines[name] = engine
        logger.debug("已注册搜索引擎: %s", name)

    def unregister_engine(self, name: str) -> None:
        """注销搜索引擎。

        Args:
            name: 引擎名称标识。
        """
        if name in self.engines:
            del self.engines[name]
            logger.debug("已注销搜索引擎: %s", name)

    def search(
        self,
        query: str,
        sources: Optional[List[str]] = None,
        max_results: int = 10,
    ) -> List[SearchResult]:
        """执行多源聚合搜索。

        Args:
            query: 搜索查询字符串。
            sources: 指定搜索源列表。如果为 None，使用所有已注册引擎。
            max_results: 每个引擎的最大结果数，默认为 10。

        Returns:
            去重排序后的 SearchResult 列表。
        """
        if not query or not query.strip():
            logger.warning("搜索查询为空")
            return []

        # 确定使用的搜索引擎
        engine_names = sources if sources else list(self.engines.keys())
        active_engines = [
            self.engines[name]
            for name in engine_names
            if name in self.engines
        ]

        if not active_engines:
            logger.warning("没有可用的搜索引擎: %s", engine_names)
            return []

        logger.info(
            "开始聚合搜索: query='%s', sources=%s",
            query,
            [e.name for e in active_engines],
        )

        # 尝试从缓存获取
        if self.cache_enabled:
            cached = self._get_from_cache(query, engine_names)
            if cached is not None:
                logger.info("从缓存获取搜索结果: %d 条", len(cached))
                return cached

        # 并行执行搜索（使用顺序执行，因为是标准库）
        all_results: List[SearchResult] = []
        for engine in active_engines:
            try:
                results = engine.search(query, max_results)
                all_results.extend(results)
                logger.info(
                    "引擎 %s 返回 %d 条结果",
                    engine.name,
                    len(results),
                )
            except Exception as e:
                logger.error("引擎 %s 搜索失败: %s", engine.name, e)

        # 去重
        deduplicated = self._deduplicate(all_results)
        logger.info("去重后剩余 %d 条结果", len(deduplicated))

        # 排序
        sorted_results = self._sort_results(deduplicated)

        # 缓存结果
        if self.cache_enabled and sorted_results:
            self._save_to_cache(query, engine_names, sorted_results)

        return sorted_results

    def _deduplicate(self, results: List[SearchResult]) -> List[SearchResult]:
        """对搜索结果进行去重。

        基于 URL 的规范化形式进行去重，保留评分最高的结果。

        Args:
            results: 原始搜索结果列表。

        Returns:
            去重后的搜索结果列表。
        """
        seen: Dict[str, SearchResult] = {}
        for result in results:
            key = normalize_url(result.url)
            if not key:
                key = result.title.lower().strip()
            if key in seen:
                if result.score > seen[key].score:
                    seen[key] = result
            else:
                seen[key] = result
        return list(seen.values())

    def _sort_results(self, results: List[SearchResult]) -> List[SearchResult]:
        """按相关度评分对搜索结果排序。

        Args:
            results: 搜索结果列表。

        Returns:
            排序后的搜索结果列表。
        """
        return sorted(results, key=lambda r: r.score, reverse=True)

    def _get_cache_key(self, query: str, sources: List[str]) -> str:
        """生成缓存键。

        Args:
            query: 搜索查询。
            sources: 搜索源列表。

        Returns:
            缓存键字符串。
        """
        content = f"{query}|{'|'.join(sorted(sources))}"
        return hashlib.md5(content.encode("utf-8")).hexdigest()

    def _get_from_cache(
        self, query: str, sources: List[str]
    ) -> Optional[List[SearchResult]]:
        """从缓存获取搜索结果。

        Args:
            query: 搜索查询。
            sources: 搜索源列表。

        Returns:
            缓存的搜索结果列表，缓存未命中返回 None。
        """
        import time

        cache_key = self._get_cache_key(query, sources)
        cache_file = self.cache_dir / f"search_{cache_key}.json"

        if not cache_file.exists():
            return None

        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                cache_data = json.load(f)

            # 检查缓存是否过期
            cached_at = cache_data.get("cached_at", 0)
            if time.time() - cached_at > self.cache_ttl:
                cache_file.unlink()
                return None

            results = [
                SearchResult.from_dict(item)
                for item in cache_data.get("results", [])
            ]
            return results if results else None

        except (json.JSONDecodeError, IOError, KeyError) as e:
            logger.debug("读取缓存失败: %s", e)
            return None

    def _save_to_cache(
        self, query: str, sources: List[str], results: List[SearchResult]
    ) -> None:
        """将搜索结果保存到缓存。

        Args:
            query: 搜索查询。
            sources: 搜索源列表。
            results: 搜索结果列表。
        """
        import time

        cache_key = self._get_cache_key(query, sources)
        cache_file = self.cache_dir / f"search_{cache_key}.json"

        try:
            cache_data = {
                "query": query,
                "sources": sources,
                "cached_at": time.time(),
                "results": [r.to_dict() for r in results],
            }
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            logger.debug("搜索结果已缓存: %s", cache_file)
        except IOError as e:
            logger.debug("保存缓存失败: %s", e)

    def clear_cache(self) -> int:
        """清除所有搜索缓存。

        Returns:
            删除的缓存文件数量。
        """
        count = 0
        if self.cache_dir.exists():
            for cache_file in self.cache_dir.glob("search_*.json"):
                try:
                    cache_file.unlink()
                    count += 1
                except IOError:
                    continue
        logger.info("已清除 %d 个缓存文件", count)
        return count

    def list_engines(self) -> List[str]:
        """列出所有已注册的搜索引擎。

        Returns:
            引擎名称列表。
        """
        return list(self.engines.keys())

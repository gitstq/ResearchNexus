"""ResearchNexus GitHub 代码搜索模块。

使用 GitHub Search API（免费，无需 API Key）搜索代码仓库。
"""

import json
import urllib.parse
import urllib.request
from typing import List, Optional

from research_nexus.search.base import BaseSearchEngine, SearchResult
from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)


class GitHubSearchEngine(BaseSearchEngine):
    """GitHub 代码搜索引擎。

    使用 GitHub 公开 Search API 搜索仓库，无需认证。
    GitHub Search API 文档: https://docs.github.com/en/rest/search
    """

    GITHUB_SEARCH_URL = "https://api.github.com/search/repositories"
    GITHUB_RAW_URL = "https://raw.githubusercontent.com"
    USER_AGENT = "ResearchNexus/1.0"

    def __init__(self, timeout: int = 30) -> None:
        """初始化 GitHub 搜索引擎。

        Args:
            timeout: 请求超时时间（秒），默认为 30。
        """
        super().__init__(timeout=timeout)
        self.name = "github"

    def search(self, query: str, max_results: int = 10) -> List[SearchResult]:
        """在 GitHub 上搜索仓库。

        Args:
            query: 搜索查询字符串。
            max_results: 最大返回结果数，默认为 10。

        Returns:
            SearchResult 列表。
        """
        if not self.validate_query(query):
            logger.warning("无效的搜索查询: %s", query)
            return []

        query = self.normalize_query(query)
        logger.info("执行 GitHub 搜索: %s (最多 %d 条结果)", query, max_results)

        try:
            json_content = self._fetch_api(query, max_results)
            if not json_content:
                logger.warning("未能获取 GitHub 搜索结果")
                return []

            results = self._parse_json(json_content)
            logger.info("GitHub 搜索完成，获取 %d 条结果", len(results))
            return results

        except Exception as e:
            logger.error("GitHub 搜索失败: %s", e)
            return []

    def _fetch_api(self, query: str, max_results: int) -> Optional[str]:
        """从 GitHub API 获取 JSON 搜索结果。

        Args:
            query: 搜索查询字符串。
            max_results: 最大结果数。

        Returns:
            JSON 内容字符串，失败返回 None。
        """
        params = urllib.parse.urlencode({
            "q": query,
            "sort": "stars",
            "order": "desc",
            "per_page": min(max_results, 30),
        })

        url = f"{self.GITHUB_SEARCH_URL}?{params}"

        try:
            req = urllib.request.Request(url)
            req.add_header("User-Agent", self.USER_AGENT)
            req.add_header("Accept", "application/vnd.github.v3+json")
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                return response.read().decode("utf-8", errors="replace")
        except urllib.error.URLError as e:
            logger.error("GitHub API 请求失败: %s", e)
            return None
        except Exception as e:
            logger.error("获取 GitHub 数据失败: %s", e)
            return None

    def _parse_json(self, json_content: str) -> List[SearchResult]:
        """解析 GitHub API 返回的 JSON 内容。

        Args:
            json_content: JSON 格式的搜索结果。

        Returns:
            解析出的 SearchResult 列表。
        """
        results: List[SearchResult] = []

        try:
            data = json.loads(json_content)
        except json.JSONDecodeError as e:
            logger.error("JSON 解析失败: %s", e)
            return results

        if "items" not in data:
            logger.warning("GitHub API 返回数据格式异常")
            return results

        for item in data["items"]:
            try:
                result = self._parse_item(item)
                if result:
                    results.append(result)
            except Exception as e:
                logger.debug("解析仓库条目失败: %s", e)
                continue

        return results

    def _parse_item(self, item: dict) -> Optional[SearchResult]:
        """解析单个 GitHub 仓库条目。

        Args:
            item: 仓库数据字典。

        Returns:
            SearchResult 或 None（解析失败时）。
        """
        name = item.get("full_name", "")
        html_url = item.get("html_url", "")
        description = item.get("description", "") or "无描述"

        # 截断过长的描述
        snippet = description[:300] + "..." if len(description) > 300 else description

        # 计算评分（基于 stars 和 forks）
        stars = item.get("stargazers_count", 0) or 0
        forks = item.get("forks_count", 0) or 0
        score = min(1.0, (stars + forks * 0.5) / 10000.0)

        # 如果 API 提供了评分，使用 API 的评分
        api_score = item.get("score", 0)
        if api_score:
            score = min(1.0, api_score / 100.0)

        metadata = {
            "language": item.get("language", ""),
            "stars": stars,
            "forks": forks,
            "topics": item.get("topics", []),
            "created_at": item.get("created_at", ""),
            "updated_at": item.get("updated_at", ""),
            "license": (
                item.get("license", {}).get("name", "")
                if item.get("license")
                else ""
            ),
            "owner": item.get("owner", {}).get("login", "") if item.get("owner") else "",
        }

        return SearchResult(
            title=name,
            url=html_url,
            snippet=snippet,
            source="github",
            score=score,
            metadata=metadata,
        )

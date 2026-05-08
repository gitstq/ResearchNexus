"""ResearchNexus Web 搜索引擎模块。

使用 DuckDuckGo HTML 版本进行网页搜索，无需 API Key。
通过 urllib 发送请求，使用 html.parser 解析结果。
"""

import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import List, Optional

from research_nexus.search.base import BaseSearchEngine, SearchResult
from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)


class _DuckDuckGoHTMLParser(HTMLParser):
    """DuckDuckGo HTML 搜索结果解析器。

    解析 DuckDuckGo HTML 搜索页面，提取搜索结果。

    Attributes:
        results: 解析到的搜索结果列表。
        _current_result: 当前正在解析的结果。
        _in_result: 是否在结果区域内。
        _in_title: 是否在标题标签内。
        _in_snippet: 是否在摘要标签内。
        _capture_text: 是否正在捕获文本内容。
        _current_tag: 当前处理的标签名。
        _current_class: 当前标签的 class 属性。
    """

    def __init__(self) -> None:
        """初始化解析器。"""
        super().__init__()
        self.results: List[SearchResult] = []
        self._current_result: Optional[dict] = None
        self._in_result: bool = False
        self._in_title: bool = False
        self._in_snippet: bool = False
        self._current_tag: str = ""
        self._current_class: str = ""
        self._capture_text: bool = False
        self._text_buffer: str = ""

    def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
        """处理开始标签。

        Args:
            tag: 标签名。
            attrs: 属性列表。
        """
        tag_lower = tag.lower()
        attrs_dict = dict(attrs)
        class_attr = attrs_dict.get("class", "").lower()
        self._current_tag = tag_lower
        self._current_class = class_attr

        # 检测结果容器
        if tag_lower == "div" and ("result" in class_attr or "web-result" in class_attr):
            self._in_result = True
            self._current_result = {"title": "", "url": "", "snippet": ""}

        # 检测标题链接
        if self._in_result and tag_lower == "a" and self._current_result is not None:
            href = attrs_dict.get("href", "")
            if href and href.startswith("http"):
                self._current_result["url"] = href
                self._in_title = True
                self._text_buffer = ""

        # 检测摘要区域
        if self._in_result and tag_lower in ("span", "p", "div"):
            if any(
                kw in class_attr
                for kw in ("result__snippet", "snippet", "description", "abstract")
            ):
                self._in_snippet = True
                self._text_buffer = ""

    def handle_endtag(self, tag: str) -> None:
        """处理结束标签。

        Args:
            tag: 标签名。
        """
        tag_lower = tag.lower()

        if tag_lower == "a" and self._in_title and self._current_result is not None:
            self._current_result["title"] = self._text_buffer.strip()
            self._in_title = False
            self._text_buffer = ""

        if self._in_snippet and tag_lower in ("span", "p", "div"):
            if self._current_result is not None:
                self._current_result["snippet"] = self._text_buffer.strip()
            self._in_snippet = False
            self._text_buffer = ""

        # 结果容器结束
        if tag_lower == "div" and self._in_result and self._current_result is not None:
            if self._current_result.get("title") and self._current_result.get("url"):
                result = SearchResult(
                    title=self._current_result["title"],
                    url=self._current_result["url"],
                    snippet=self._current_result.get("snippet", ""),
                    source="web",
                    metadata={"engine": "duckduckgo"},
                )
                self.results.append(result)
            self._in_result = False
            self._current_result = None

    def handle_data(self, data: str) -> None:
        """处理文本数据。

        Args:
            data: 文本内容。
        """
        if self._in_title or self._in_snippet:
            self._text_buffer += data


class WebSearchEngine(BaseSearchEngine):
    """Web 搜索引擎。

    使用 DuckDuckGo HTML 版本进行搜索，无需 API Key。
    """

    DUCKDUCKGO_URL = "https://html.duckduckgo.com/html/"
    USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    def __init__(self, timeout: int = 30) -> None:
        """初始化 Web 搜索引擎。

        Args:
            timeout: 请求超时时间（秒），默认为 30。
        """
        super().__init__(timeout=timeout)
        self.name = "web"

    def search(self, query: str, max_results: int = 10) -> List[SearchResult]:
        """执行 Web 搜索。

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
        logger.info("执行 Web 搜索: %s (最多 %d 条结果)", query, max_results)

        try:
            html_content = self._fetch_html(query)
            if not html_content:
                logger.warning("未能获取搜索结果页面")
                return []

            results = self._parse_html(html_content)
            results = results[:max_results]

            # 计算相关度评分
            query_terms = set(query.lower().split())
            for result in results:
                result.score = self._calculate_relevance(result, query_terms)

            logger.info("Web 搜索完成，获取 %d 条结果", len(results))
            return results

        except Exception as e:
            logger.error("Web 搜索失败: %s", e)
            return []

    def _fetch_html(self, query: str) -> Optional[str]:
        """从 DuckDuckGo 获取 HTML 搜索结果页面。

        Args:
            query: 搜索查询字符串。

        Returns:
            HTML 内容字符串，失败返回 None。
        """
        form_data = urllib.parse.urlencode({"q": query}).encode("utf-8")
        req = urllib.request.Request(
            self.DUCKDUCKGO_URL,
            data=form_data,
            headers={"User-Agent": self.USER_AGENT},
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                return response.read().decode("utf-8", errors="replace")
        except urllib.error.URLError as e:
            logger.error("网络请求失败: %s", e)
            return None
        except Exception as e:
            logger.error("获取 HTML 失败: %s", e)
            return None

    def _parse_html(self, html_content: str) -> List[SearchResult]:
        """解析 HTML 内容提取搜索结果。

        Args:
            html_content: HTML 页面内容。

        Returns:
            解析出的 SearchResult 列表。
        """
        parser = _DuckDuckGoHTMLParser()
        try:
            parser.feed(html_content)
        except Exception as e:
            logger.error("HTML 解析错误: %s", e)

        return parser.results

    def _calculate_relevance(self, result: SearchResult, query_terms: set) -> float:
        """计算搜索结果与查询的相关度评分。

        Args:
            result: 搜索结果。
            query_terms: 查询词集合。

        Returns:
            0 到 1 之间的相关度评分。
        """
        if not query_terms:
            return 0.5

        text = f"{result.title} {result.snippet}".lower()
        text_terms = set(re.findall(r"\w+", text))
        overlap = query_terms & text_terms

        if not query_terms:
            return 0.0
        return len(overlap) / len(query_terms)

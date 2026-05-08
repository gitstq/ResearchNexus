"""ResearchNexus arXiv 论文搜索模块。

使用 arXiv API（免费，无需 API Key）搜索学术论文。
"""

import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from typing import List, Optional

from research_nexus.search.base import BaseSearchEngine, SearchResult
from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)


class _HTMLStripParser(HTMLParser):
    """简单的 HTML 标签去除器。

    Attributes:
        _text: 去除标签后的纯文本。
    """

    def __init__(self) -> None:
        """初始化解析器。"""
        super().__init__()
        self._text: str = ""

    def handle_data(self, data: str) -> None:
        """收集文本数据。

        Args:
            data: 文本内容。
        """
        self._text += data

    def get_text(self) -> str:
        """获取去除标签后的文本。

        Returns:
            纯文本字符串。
        """
        return self._text.strip()


def _strip_html(html_str: str) -> str:
    """去除字符串中的 HTML 标签。

    Args:
        html_str: 可能包含 HTML 标签的字符串。

    Returns:
        纯文本字符串。
    """
    parser = _HTMLStripParser()
    parser.feed(html_str)
    return parser.get_text()


class ArxivSearchEngine(BaseSearchEngine):
    """arXiv 论文搜索引擎。

    使用 arXiv API 搜索学术论文，无需 API Key。
    arXiv API 文档: https://arxiv.org/help/api
    """

    ARXIV_API_URL = "http://export.arxiv.org/api/query"
    ARXIV_ABSTRACT_URL = "https://arxiv.org/abs/"

    def __init__(self, timeout: int = 30) -> None:
        """初始化 arXiv 搜索引擎。

        Args:
            timeout: 请求超时时间（秒），默认为 30。
        """
        super().__init__(timeout=timeout)
        self.name = "arxiv"

    def search(self, query: str, max_results: int = 10) -> List[SearchResult]:
        """在 arXiv 上搜索论文。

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
        logger.info("执行 arXiv 搜索: %s (最多 %d 条结果)", query, max_results)

        try:
            xml_content = self._fetch_api(query, max_results)
            if not xml_content:
                logger.warning("未能获取 arXiv 搜索结果")
                return []

            results = self._parse_xml(xml_content)
            logger.info("arXiv 搜索完成，获取 %d 条结果", len(results))
            return results

        except Exception as e:
            logger.error("arXiv 搜索失败: %s", e)
            return []

    def _fetch_api(self, query: str, max_results: int) -> Optional[str]:
        """从 arXiv API 获取 XML 搜索结果。

        Args:
            query: 搜索查询字符串。
            max_results: 最大结果数。

        Returns:
            XML 内容字符串，失败返回 None。
        """
        params = urllib.parse.urlencode({
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": min(max_results, 50),
            "sortBy": "relevance",
            "sortOrder": "descending",
        })

        url = f"{self.ARXIV_API_URL}?{params}"

        try:
            req = urllib.request.Request(url)
            req.add_header("User-Agent", "ResearchNexus/1.0")
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                return response.read().decode("utf-8", errors="replace")
        except urllib.error.URLError as e:
            logger.error("arXiv API 请求失败: %s", e)
            return None
        except Exception as e:
            logger.error("获取 arXiv 数据失败: %s", e)
            return None

    def _parse_xml(self, xml_content: str) -> List[SearchResult]:
        """解析 arXiv API 返回的 XML 内容。

        Args:
            xml_content: XML 格式的搜索结果。

        Returns:
            解析出的 SearchResult 列表。
        """
        results: List[SearchResult] = []
        ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}

        try:
            root = ET.fromstring(xml_content)
        except ET.ParseError as e:
            logger.error("XML 解析失败: %s", e)
            return results

        entries = root.findall("atom:entry", ns)
        if not entries:
            entries = root.findall("{http://www.w3.org/2005/Atom}entry")

        for entry in entries:
            try:
                result = self._parse_entry(entry, ns)
                if result:
                    results.append(result)
            except Exception as e:
                logger.debug("解析条目失败: %s", e)
                continue

        return results

    def _parse_entry(
        self, entry: ET.Element, ns: dict
    ) -> Optional[SearchResult]:
        """解析单个 arXiv 条目。

        Args:
            entry: XML 条目元素。
            ns: XML 命名空间字典。

        Returns:
            SearchResult 或 None（解析失败时）。
        """
        def get_text(element: ET.Element, path: str, namespaces: dict) -> str:
            """安全获取 XML 元素文本。"""
            el = element.find(path, namespaces)
            if el is None:
                el = element.find(path)
            return el.text.strip() if el is not None and el.text else ""

        # 获取标题
        title = get_text(entry, "atom:title", ns)
        title = re.sub(r"\s+", " ", title).strip()

        # 获取摘要
        summary = get_text(entry, "atom:summary", ns)
        summary = re.sub(r"\s+", " ", summary).strip()

        # 获取链接
        url = ""
        for link in entry.findall("atom:link", ns):
            if link is None:
                link = entry.find("atom:link")
            if link is not None:
                link_type = link.get("type", "")
                link_href = link.get("href", "")
                if "html" in link_type or "abstract" in link_href:
                    url = link_href
                    break
        if not url:
            # 尝试从 id 获取
            entry_id = get_text(entry, "atom:id", ns)
            if entry_id:
                url = entry_id.replace("http://", "https://")

        # 获取作者
        authors: List[str] = []
        for author in entry.findall("atom:author", ns):
            name_el = author.find("atom:name", ns)
            if name_el is None:
                name_el = author.find("atom:name")
            if name_el is not None and name_el.text:
                authors.append(name_el.text.strip())

        # 获取分类
        categories: List[str] = []
        for cat in entry.findall("atom:category", ns):
            term = cat.get("term", "")
            if term:
                categories.append(term)

        # 获取发布日期
        published = get_text(entry, "atom:published", ns)

        # 获取 arXiv ID
        arxiv_id = ""
        for link in entry.findall("atom:id", ns):
            if link is None:
                link = entry.find("atom:id")
            if link is not None and link.text:
                arxiv_id = link.text.strip()
                # 提取纯 ID
                id_match = re.search(r"(\d{4}\.\d{4,5})", arxiv_id)
                if id_match:
                    arxiv_id = id_match.group(1)
                break

        # 截断摘要
        snippet = summary[:300] + "..." if len(summary) > 300 else summary

        metadata = {
            "authors": authors[:5],
            "categories": categories,
            "published": published,
            "arxiv_id": arxiv_id,
        }

        return SearchResult(
            title=title,
            url=url,
            snippet=snippet,
            source="arxiv",
            metadata=metadata,
        )

"""ResearchNexus HTML 内容提取模块。

使用标准库 html.parser 从 HTML 页面中提取正文内容。
"""

import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple

from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)


class _ContentExtractor(HTMLParser):
    """HTML 正文内容提取器。

    通过分析 HTML 结构，提取页面的主要文本内容，
    去除导航、广告、页脚等非正文内容。

    Attributes:
        text_blocks: 提取到的文本块列表。
        _current_tag: 当前处理的标签名。
        _current_attrs: 当前标签的属性。
        _skip_tags: 需要跳过的标签集合。
        _content_tags: 正文内容标签集合。
        _in_skip: 是否在需要跳过的区域内。
        _skip_depth: 跳过区域的嵌套深度。
        _current_text: 当前正在收集的文本。
        _title: 页面标题。
        _in_title: 是否在标题标签内。
        _meta_description: 页面元描述。
        _block_tags: 块级标签集合。
    """

    # 需要跳过的标签（导航、脚本、样式等）
    SKIP_TAGS = frozenset({
        "script", "style", "nav", "footer", "header",
        "aside", "noscript", "iframe", "svg",
    })

    # 可能包含正文内容的标签
    CONTENT_TAGS = frozenset({
        "p", "div", "article", "section", "main",
        "td", "li", "blockquote", "pre", "span",
    })

    # 块级标签（遇到时保存当前文本块）
    BLOCK_TAGS = frozenset({
        "p", "div", "h1", "h2", "h3", "h4", "h5", "h6",
        "li", "br", "tr", "blockquote", "pre", "hr",
    })

    def __init__(self) -> None:
        """初始化内容提取器。"""
        super().__init__()
        self.text_blocks: List[str] = []
        self._current_tag: str = ""
        self._current_attrs: Dict[str, str] = {}
        self._in_skip: bool = False
        self._skip_depth: int = 0
        self._current_text: str = ""
        self._title: str = ""
        self._in_title: bool = False
        self._meta_description: str = ""

    def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
        """处理开始标签。

        Args:
            tag: 标签名。
            attrs: 属性列表。
        """
        tag_lower = tag.lower()
        self._current_tag = tag_lower
        self._current_attrs = dict(attrs)
        class_attr = self._current_attrs.get("class", "").lower()
        role_attr = self._current_attrs.get("role", "").lower()
        id_attr = self._current_attrs.get("id", "").lower()

        # 检查是否需要跳过
        if tag_lower in self.SKIP_TAGS:
            self._in_skip = True
            self._skip_depth += 1
            return

        # 通过 class/role/id 判断是否为非正文内容
        skip_keywords = {
            "nav", "menu", "sidebar", "footer", "header",
            "ad", "banner", "cookie", "popup", "modal",
            "comment", "social", "share", "related",
        }
        combined_text = f"{class_attr} {role_attr} {id_attr}"
        if any(kw in combined_text for kw in skip_keywords):
            self._in_skip = True
            self._skip_depth += 1
            return

        # 处理标题
        if tag_lower == "title":
            self._in_title = True
            self._current_text = ""

        # 处理 meta description
        if tag_lower == "meta":
            name = self._current_attrs.get("name", "").lower()
            if name == "description":
                self._meta_description = self._current_attrs.get("content", "")

        # 块级标签开始时保存之前的文本
        if tag_lower in self.BLOCK_TAGS and self._current_text.strip():
            self._flush_text()

    def handle_endtag(self, tag: str) -> None:
        """处理结束标签。

        Args:
            tag: 标签名。
        """
        tag_lower = tag.lower()

        # 处理跳过区域结束
        if tag_lower in self.SKIP_TAGS and self._in_skip:
            self._skip_depth -= 1
            if self._skip_depth <= 0:
                self._in_skip = False
                self._skip_depth = 0
            return

        # 处理标题结束
        if tag_lower == "title" and self._in_title:
            self._title = self._current_text.strip()
            self._in_title = False
            self._current_text = ""

        # 块级标签结束时保存文本
        if tag_lower in self.BLOCK_TAGS:
            self._flush_text()

    def handle_data(self, data: str) -> None:
        """处理文本数据。

        Args:
            data: 文本内容。
        """
        if self._in_skip:
            return

        if self._in_title:
            self._current_text += data
            return

        self._current_text += data

    def handle_entityref(self, name: str) -> None:
        """处理 HTML 字符实体引用。

        Args:
            name: 实体名称（如 'amp', 'lt'）。
        """
        entities = {
            "amp": "&", "lt": "<", "gt": ">",
            "quot": '"', "apos": "'", "nbsp": " ",
        }
        char = entities.get(name, f"&{name};")
        if not self._in_skip:
            self._current_text += char

    def handle_charref(self, name: str) -> None:
        """处理数字字符引用。

        Args:
            name: 数字引用（如 '160' 或 'xa0'）。
        """
        try:
            if name.startswith("x") or name.startswith("X"):
                char = chr(int(name[1:], 16))
            else:
                char = chr(int(name))
            if not self._in_skip:
                self._current_text += char
        except (ValueError, OverflowError):
            pass

    def _flush_text(self) -> None:
        """将当前收集的文本保存为文本块。"""
        text = self._current_text.strip()
        if text and len(text) > 10:
            self.text_blocks.append(text)
        self._current_text = ""

    def get_content(self) -> Tuple[str, str, str]:
        """获取提取的内容。

        Returns:
            包含 (标题, 元描述, 正文内容) 的元组。
        """
        self._flush_text()
        content = "\n\n".join(self.text_blocks)
        return self._title, self._meta_description, content


class HTMLExtractor:
    """HTML 内容提取器。

    从 URL 或 HTML 字符串中提取正文内容。

    Attributes:
        timeout: 请求超时时间（秒）。
        user_agent: HTTP 请求的 User-Agent 头。
    """

    DEFAULT_USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    def __init__(self, timeout: int = 30) -> None:
        """初始化 HTML 提取器。

        Args:
            timeout: 请求超时时间（秒），默认为 30。
        """
        self.timeout = timeout
        self.user_agent = self.DEFAULT_USER_AGENT

    def extract_from_url(self, url: str) -> Dict[str, Optional[str]]:
        """从 URL 提取内容。

        Args:
            url: 目标网页 URL。

        Returns:
            包含提取结果的字典：
            - 'title': 页面标题
            - 'description': 元描述
            - 'content': 正文内容
            - 'url': 原始 URL
            - 'error': 错误信息（如果有）
        """
        result: Dict[str, Optional[str]] = {
            "title": None,
            "description": None,
            "content": None,
            "url": url,
            "error": None,
        }

        logger.info("正在提取 URL 内容: %s", url)

        html_content = self._fetch_url(url)
        if not html_content:
            result["error"] = f"无法获取 URL 内容: {url}"
            return result

        title, description, content = self.extract_from_html(html_content)
        result["title"] = title
        result["description"] = description
        result["content"] = content

        logger.info(
            "内容提取完成: 标题='%s', 内容长度=%d",
            title,
            len(content) if content else 0,
        )
        return result

    def extract_from_html(self, html_content: str) -> Tuple[str, str, str]:
        """从 HTML 字符串提取内容。

        Args:
            html_content: HTML 格式的字符串。

        Returns:
            包含 (标题, 元描述, 正文内容) 的元组。
        """
        extractor = _ContentExtractor()
        try:
            extractor.feed(html_content)
        except Exception as e:
            logger.error("HTML 解析错误: %s", e)

        return extractor.get_content()

    def _fetch_url(self, url: str) -> Optional[str]:
        """获取 URL 的 HTML 内容。

        Args:
            url: 目标 URL。

        Returns:
            HTML 内容字符串，失败返回 None。
        """
        try:
            req = urllib.request.Request(url)
            req.add_header("User-Agent", self.user_agent)
            req.add_header("Accept", "text/html,application/xhtml+xml")
            req.add_header("Accept-Language", "zh-CN,zh;q=0.9,en;q=0.8")

            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                content_type = response.headers.get("Content-Type", "")
                if "text/html" not in content_type and "application/xhtml" not in content_type:
                    logger.warning("非 HTML 内容类型: %s", content_type)
                return response.read().decode("utf-8", errors="replace")

        except urllib.error.URLError as e:
            logger.error("URL 请求失败: %s", e)
            return None
        except Exception as e:
            logger.error("获取 URL 内容失败: %s", e)
            return None

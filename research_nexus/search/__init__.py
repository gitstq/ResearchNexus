"""ResearchNexus 搜索模块初始化。"""

from research_nexus.search.base import BaseSearchEngine, SearchResult
from research_nexus.search.web_search import WebSearchEngine
from research_nexus.search.arxiv_search import ArxivSearchEngine
from research_nexus.search.github_search import GitHubSearchEngine
from research_nexus.search.aggregator import SearchAggregator

__all__ = [
    "BaseSearchEngine",
    "SearchResult",
    "WebSearchEngine",
    "ArxivSearchEngine",
    "GitHubSearchEngine",
    "SearchAggregator",
]

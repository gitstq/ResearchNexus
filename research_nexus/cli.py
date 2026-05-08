"""ResearchNexus CLI 命令解析模块。

提供命令行接口的参数解析和命令分发。
"""

import argparse
import sys
from typing import List, Optional

from research_nexus import __version__
from research_nexus.config import Config
from research_nexus.extractor.html_extractor import HTMLExtractor
from research_nexus.extractor.summary import SummaryGenerator
from research_nexus.knowledge.entity import EntityRecognizer
from research_nexus.knowledge.graph import KnowledgeGraph
from research_nexus.knowledge.storage import KnowledgeStorage
from research_nexus.project.manager import ProjectManager
from research_nexus.project.report import ReportGenerator
from research_nexus.search.aggregator import SearchAggregator
from research_nexus.utils.logger import get_logger, setup_logger

logger = get_logger(__name__)


def create_parser() -> argparse.ArgumentParser:
    """创建 CLI 参数解析器。

    Returns:
        配置好的 ArgumentParser 实例。
    """
    parser = argparse.ArgumentParser(
        prog="research-nexus",
        description="ResearchNexus - 轻量级本地AI研究工作台",
        epilog="使用 'research-nexus <command> --help' 查看子命令帮助",
    )
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"ResearchNexus v{__version__}",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试模式（详细日志输出）",
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # search 命令
    search_parser = subparsers.add_parser(
        "search", help="多源搜索", aliases=["s"]
    )
    search_parser.add_argument(
        "query",
        nargs="?",
        default=None,
        help="搜索查询",
    )
    search_parser.add_argument(
        "-s", "--sources",
        type=str,
        default=None,
        help="指定搜索源，逗号分隔（如: web,arxiv,github）",
    )
    search_parser.add_argument(
        "-n", "--max-results",
        type=int,
        default=10,
        help="每个引擎最大结果数（默认: 10）",
    )
    search_parser.add_argument(
        "--no-cache",
        action="store_true",
        help="禁用搜索缓存",
    )

    # extract 命令
    extract_parser = subparsers.add_parser(
        "extract", help="提取网页内容", aliases=["e"]
    )
    extract_parser.add_argument(
        "url",
        nargs="?",
        default=None,
        help="要提取的网页 URL",
    )
    extract_parser.add_argument(
        "--keywords",
        action="store_true",
        help="同时提取关键词",
    )
    extract_parser.add_argument(
        "--summary",
        action="store_true",
        help="同时生成摘要",
    )

    # project 命令
    project_parser = subparsers.add_parser(
        "project", help="研究项目管理", aliases=["p"]
    )
    project_subparsers = project_parser.add_subparsers(
        dest="project_command", help="项目子命令"
    )

    # project create
    create_p = project_subparsers.add_parser("create", help="创建研究项目")
    create_p.add_argument("name", help="项目名称")
    create_p.add_argument("-d", "--description", default="", help="项目描述")

    # project list
    project_subparsers.add_parser("list", help="列出所有项目")

    # project delete
    delete_p = project_subparsers.add_parser("delete", help="删除项目")
    delete_p.add_argument("name", help="项目名称")

    # project show
    show_p = project_subparsers.add_parser("show", help="查看项目详情")
    show_p.add_argument("name", help="项目名称")

    # project add
    add_p = project_subparsers.add_parser("add", help="添加来源到项目")
    add_p.add_argument("project", help="项目名称")
    add_p.add_argument("--title", required=True, help="来源标题")
    add_p.add_argument("--url", required=True, help="来源 URL")
    add_p.add_argument("--type", default="web", help="来源类型（默认: web）")
    add_p.add_argument("--snippet", default="", help="来源摘要")

    # project note
    note_p = project_subparsers.add_parser("note", help="添加笔记到项目")
    note_p.add_argument("project", help="项目名称")
    note_p.add_argument("--content", required=True, help="笔记内容")
    note_p.add_argument("--type", default="general", help="笔记类型")

    # project report
    report_p = project_subparsers.add_parser("report", help="生成项目报告")
    report_p.add_argument("project", help="项目名称")
    report_p.add_argument(
        "--format", "-f",
        choices=["md", "markdown", "html", "json"],
        default="markdown",
        help="报告格式（默认: markdown）",
    )
    report_p.add_argument("--output", "-o", default=None, help="输出文件路径")

    # knowledge 命令
    knowledge_parser = subparsers.add_parser(
        "knowledge", help="知识图谱管理", aliases=["k"]
    )
    knowledge_subparsers = knowledge_parser.add_subparsers(
        dest="knowledge_command", help="知识图谱子命令"
    )

    # knowledge graph
    graph_p = knowledge_subparsers.add_parser("graph", help="查看/构建知识图谱")
    graph_p.add_argument("project", help="项目名称")
    graph_p.add_argument(
        "--rebuild",
        action="store_true",
        help="重新构建知识图谱",
    )

    # knowledge list
    knowledge_subparsers.add_parser("list", help="列出所有知识图谱")

    # knowledge export
    export_k = knowledge_subparsers.add_parser("export", help="导出知识图谱")
    export_k.add_argument("name", help="图谱名称")
    export_k.add_argument("--output", "-o", required=True, help="输出文件路径")

    # config 命令
    config_parser = subparsers.add_parser(
        "config", help="配置管理", aliases=["c"]
    )
    config_parser.add_argument(
        "--get", metavar="KEY",
        help="获取配置值",
    )
    config_parser.add_argument(
        "--set", nargs=2, metavar=("KEY", "VALUE"),
        help="设置配置值",
    )
    config_parser.add_argument(
        "--show",
        action="store_true",
        help="显示完整配置",
    )
    config_parser.add_argument(
        "--reset",
        action="store_true",
        help="重置为默认配置",
    )

    return parser


class CLI:
    """命令行接口控制器。

    负责解析命令行参数并分发到对应的处理函数。

    Attributes:
        parser: 参数解析器。
        config: 配置管理器。
    """

    def __init__(self) -> None:
        """初始化 CLI 控制器。"""
        self.parser = create_parser()
        self.config = Config()

    def run(self, args: Optional[List[str]] = None) -> int:
        """运行 CLI。

        Args:
            args: 命令行参数列表。如果为 None，使用 sys.argv。

        Returns:
            退出码（0 表示成功，非 0 表示错误）。
        """
        parsed = self.parser.parse_args(args)

        # 调试模式
        if parsed.debug:
            setup_logger(level=10)  # DEBUG level

        # 确保目录存在
        self.config.ensure_dirs()

        command = parsed.command

        if not command:
            self.parser.print_help()
            return 0

        try:
            if command in ("search", "s"):
                return self._handle_search(parsed)
            elif command in ("extract", "e"):
                return self._handle_extract(parsed)
            elif command in ("project", "p"):
                return self._handle_project(parsed)
            elif command in ("knowledge", "k"):
                return self._handle_knowledge(parsed)
            elif command in ("config", "c"):
                return self._handle_config(parsed)
            else:
                self.parser.print_help()
                return 1
        except KeyboardInterrupt:
            print("\n操作已取消。")
            return 130
        except Exception as e:
            logger.error("执行命令失败: %s", e, exc_info=parsed.debug)
            print(f"错误: {e}", file=sys.stderr)
            return 1

    def _handle_search(self, args: argparse.Namespace) -> int:
        """处理搜索命令。

        Args:
            args: 解析后的命令行参数。

        Returns:
            退出码。
        """
        if not args.query:
            print("错误: 请提供搜索查询", file=sys.stderr)
            return 1

        sources = None
        if args.sources:
            sources = [s.strip() for s in args.sources.split(",")]

        aggregator = SearchAggregator(
            cache_dir=str(self.config.get_cache_dir()),
            cache_enabled=not args.no_cache and self.config.get("search.cache_enabled", True),
            cache_ttl=self.config.get("search.cache_ttl", 3600),
            timeout=self.config.get("search.timeout", 30),
        )

        results = aggregator.search(
            query=args.query,
            sources=sources,
            max_results=args.max_results,
        )

        if not results:
            print(f"未找到 '{args.query}' 的搜索结果。")
            return 0

        print(f"\n搜索结果: '{args.query}' (共 {len(results)} 条)\n")
        print("=" * 70)

        for i, result in enumerate(results, 1):
            source_label = {
                "web": "[Web]",
                "arxiv": "[arXiv]",
                "github": "[GitHub]",
            }.get(result.source, f"[{result.source}]")

            print(f"\n{i}. {source_label} {result.title}")
            print(f"   {result.url}")
            if result.snippet:
                print(f"   {result.snippet[:200]}")

            # 显示额外元数据
            meta = result.metadata
            if result.source == "arxiv":
                authors = meta.get("authors", [])
                if authors:
                    print(f"   作者: {', '.join(authors[:3])}")
                categories = meta.get("categories", [])
                if categories:
                    print(f"   分类: {', '.join(categories[:3])}")
            elif result.source == "github":
                lang = meta.get("language", "")
                stars = meta.get("stars", 0)
                if lang:
                    print(f"   语言: {lang} | Stars: {stars}")

        print(f"\n{'=' * 70}")
        return 0

    def _handle_extract(self, args: argparse.Namespace) -> int:
        """处理内容提取命令。

        Args:
            args: 解析后的命令行参数。

        Returns:
            退出码。
        """
        if not args.url:
            print("错误: 请提供 URL", file=sys.stderr)
            return 1

        extractor = HTMLExtractor(
            timeout=self.config.get("search.timeout", 30),
        )
        result = extractor.extract_from_url(args.url)

        if result.get("error"):
            print(f"错误: {result['error']}", file=sys.stderr)
            return 1

        print(f"\n标题: {result.get('title', '无标题')}")
        if result.get("description"):
            print(f"描述: {result['description'][:200]}")
        print(f"URL: {result.get('url', '')}")
        print()

        content = result.get("content", "")
        if content:
            print("内容:")
            print("-" * 50)
            # 显示前 2000 字符
            display_content = content[:2000]
            if len(content) > 2000:
                display_content += f"\n... (共 {len(content)} 字符)"
            print(display_content)
        else:
            print("未能提取到正文内容。")

        # 关键词提取
        if args.keywords and content:
            print("\n关键词:")
            print("-" * 50)
            gen = SummaryGenerator()
            keywords = gen.extract_keywords(content, top_n=10)
            for kw, weight in keywords:
                print(f"  {kw}: {weight:.4f}")

        # 摘要生成
        if args.summary and content:
            print("\n摘要:")
            print("-" * 50)
            gen = SummaryGenerator()
            summary = gen.generate_summary(content, max_sentences=5)
            print(summary)

        return 0

    def _handle_project(self, args: argparse.Namespace) -> int:
        """处理项目管理命令。

        Args:
            args: 解析后的命令行参数。

        Returns:
            退出码。
        """
        manager = ProjectManager(str(self.config.get_projects_dir()))
        cmd = args.project_command

        if not cmd:
            print(manager.display_projects())
            return 0

        if cmd == "create":
            project = manager.create_project(
                name=args.name,
                description=args.description,
            )
            print(f"项目已创建: {project.name} (ID: {project.id})")
            return 0

        elif cmd == "list":
            print(manager.display_projects())
            return 0

        elif cmd == "delete":
            if manager.delete_project(args.name):
                print(f"项目已删除: {args.name}")
            else:
                print(f"项目不存在: {args.name}", file=sys.stderr)
                return 1
            return 0

        elif cmd == "show":
            project = manager.get_project(args.name)
            if not project:
                print(f"项目不存在: {args.name}", file=sys.stderr)
                return 1
            self._display_project_detail(project)
            return 0

        elif cmd == "add":
            source = manager.add_source_to_project(
                project_name=args.project,
                title=args.title,
                url=args.url,
                source_type=args.type,
                snippet=args.snippet,
            )
            if source:
                print(f"已添加来源到项目 '{args.project}': {args.title}")
            else:
                print(f"项目不存在: {args.project}", file=sys.stderr)
                return 1
            return 0

        elif cmd == "note":
            note = manager.add_note_to_project(
                project_name=args.project,
                content=args.content,
                note_type=args.type,
            )
            if note:
                print(f"已添加笔记到项目 '{args.project}'")
            else:
                print(f"项目不存在: {args.project}", file=sys.stderr)
                return 1
            return 0

        elif cmd == "report":
            project = manager.get_project(args.project)
            if not project:
                print(f"项目不存在: {args.project}", file=sys.stderr)
                return 1

            # 尝试加载知识图谱
            kg = None
            storage = KnowledgeStorage(str(self.config.get_knowledge_dir()))
            if storage.graph_exists(args.project):
                kg = storage.load_graph(args.project)

            generator = ReportGenerator()
            report = generator.generate(
                project=project,
                format_type=args.format,
                knowledge_graph=kg,
                output_path=args.output,
            )

            if args.output:
                print(f"报告已生成: {args.output}")
            else:
                print(report)

            return 0

        else:
            print(f"未知的项目子命令: {cmd}", file=sys.stderr)
            return 1

    def _handle_knowledge(self, args: argparse.Namespace) -> int:
        """处理知识图谱命令。

        Args:
            args: 解析后的命令行参数。

        Returns:
            退出码。
        """
        storage = KnowledgeStorage(str(self.config.get_knowledge_dir()))
        cmd = args.knowledge_command

        if not cmd:
            graphs = storage.list_graphs()
            if not graphs:
                print("没有已保存的知识图谱。")
            else:
                print("已保存的知识图谱:")
                print("=" * 60)
                for g in graphs:
                    print(
                        f"  {g['name']}: "
                        f"{g['entities']} 实体, "
                        f"{g['relations']} 关系 "
                        f"(更新: {g['updated_at']})"
                    )
            return 0

        if cmd == "list":
            graphs = storage.list_graphs()
            if not graphs:
                print("没有已保存的知识图谱。")
            else:
                print("已保存的知识图谱:")
                print("=" * 60)
                for g in graphs:
                    print(
                        f"  {g['name']}: "
                        f"{g['entities']} 实体, "
                        f"{g['relations']} 关系 "
                        f"(更新: {g['updated_at']})"
                    )
            return 0

        elif cmd == "graph":
            project_name = args.project

            # 检查是否需要重建
            if args.rebuild or not storage.graph_exists(project_name):
                # 从项目数据构建知识图谱
                manager = ProjectManager(str(self.config.get_projects_dir()))
                project = manager.get_project(project_name)
                if not project:
                    print(f"项目不存在: {project_name}", file=sys.stderr)
                    return 1

                # 收集所有文本
                texts: list = []
                for source in project.sources:
                    if source.get("snippet"):
                        texts.append(source["snippet"])
                    if source.get("content"):
                        texts.append(source["content"])
                for note in project.notes:
                    if note.get("content"):
                        texts.append(note["content"])

                if not texts:
                    print(f"项目 '{project_name}' 没有可用的文本内容来构建知识图谱。")
                    return 0

                all_text = "\n\n".join(texts)
                graph = KnowledgeGraph()
                graph.build_from_text(
                    all_text,
                    min_frequency=self.config.get("knowledge.min_entity_freq", 2),
                    max_entities=self.config.get("knowledge.max_entities", 100),
                )
                storage.save_graph(graph, project_name)
                print(f"知识图谱已构建并保存: {project_name}")
            else:
                graph = storage.load_graph(project_name)
                if not graph:
                    print(f"无法加载知识图谱: {project_name}", file=sys.stderr)
                    return 1

            # 显示图谱
            print(graph.display_text())
            return 0

        elif cmd == "export":
            graph = storage.load_graph(args.name)
            if not graph:
                print(f"知识图谱不存在: {args.name}", file=sys.stderr)
                return 1

            if storage.export_graph_json(graph, args.output):
                print(f"知识图谱已导出: {args.output}")
            else:
                print("导出失败", file=sys.stderr)
                return 1
            return 0

        else:
            print(f"未知的知识图谱子命令: {cmd}", file=sys.stderr)
            return 1

    def _handle_config(self, args: argparse.Namespace) -> int:
        """处理配置管理命令。

        Args:
            args: 解析后的命令行参数。

        Returns:
            退出码。
        """
        if args.show:
            print(self.config.display())
            return 0

        if args.get:
            value = self.config.get(args.get)
            if value is None:
                print(f"配置项不存在: {args.get}", file=sys.stderr)
                return 1
            print(f"{args.get} = {value}")
            return 0

        if args.set:
            key, value = args.set
            # 尝试转换为数字或布尔值
            if value.lower() in ("true", "yes"):
                value = True
            elif value.lower() in ("false", "no"):
                value = False
            else:
                try:
                    value = int(value)
                except ValueError:
                    try:
                        value = float(value)
                    except ValueError:
                        pass

            self.config.set(key, value)
            if self.config.save():
                print(f"配置已更新: {key} = {value}")
            else:
                print("配置保存失败", file=sys.stderr)
                return 1
            return 0

        if args.reset:
            from research_nexus.config import DEFAULT_CONFIG
            self.config.data = DEFAULT_CONFIG.copy()
            if self.config.save():
                print("配置已重置为默认值。")
            else:
                print("配置重置失败", file=sys.stderr)
                return 1
            return 0

        # 无子命令时显示配置
        print(self.config.display())
        return 0

    def _display_project_detail(self, project) -> None:
        """显示项目详细信息。

        Args:
            project: ResearchProject 实例。
        """
        print(f"\n项目: {project.name}")
        print("=" * 50)
        print(f"ID: {project.id}")
        print(f"描述: {project.description or '无'}")
        print(f"状态: {project.status}")
        print(f"创建: {project.created_at}")
        print(f"更新: {project.updated_at}")
        if project.tags:
            print(f"标签: {', '.join(project.tags)}")
        print(f"来源: {len(project.sources)}")
        print(f"笔记: {len(project.notes)}")

        if project.sources:
            print(f"\n来源列表:")
            for i, source in enumerate(project.sources, 1):
                print(f"  {i}. [{source.get('type', '?')}] {source.get('title', '无标题')}")
                print(f"     {source.get('url', '')}")

        if project.notes:
            print(f"\n笔记列表:")
            for i, note in enumerate(project.notes, 1):
                content = note.get("content", "")
                note_type = note.get("type", "general")
                print(f"  {i}. [{note_type}] {content[:100]}{'...' if len(content) > 100 else ''}")

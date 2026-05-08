"""ResearchNexus 报告生成模块。

支持 Markdown、HTML 和 JSON 格式的研究报告生成。
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from research_nexus.extractor.summary import SummaryGenerator
from research_nexus.knowledge.graph import KnowledgeGraph
from research_nexus.project.manager import ResearchProject
from research_nexus.utils.helpers import (
    count_words,
    format_datetime,
    generate_timestamp,
    safe_json_dump,
    truncate_text,
)
from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)


class ReportGenerator:
    """报告生成器。

    从研究项目生成 Markdown、HTML 或 JSON 格式的报告。

    Attributes:
        summary_generator: 摘要生成器实例。
    """

    def __init__(self) -> None:
        """初始化报告生成器。"""
        self.summary_generator = SummaryGenerator()

    def generate(
        self,
        project: ResearchProject,
        format_type: str = "markdown",
        knowledge_graph: Optional[KnowledgeGraph] = None,
        output_path: Optional[str] = None,
    ) -> str:
        """生成研究报告。

        Args:
            project: 研究项目。
            format_type: 报告格式，支持 'markdown'/'html'/'json'。
            knowledge_graph: 可选的知识图谱。
            output_path: 可选的输出文件路径。

        Returns:
            生成的报告内容字符串。
        """
        format_type = format_type.lower()

        if format_type in ("md", "markdown"):
            report = self._generate_markdown(project, knowledge_graph)
        elif format_type == "html":
            report = self._generate_html(project, knowledge_graph)
        elif format_type == "json":
            report = self._generate_json(project, knowledge_graph)
        else:
            logger.warning("不支持的报告格式: %s，使用 Markdown", format_type)
            report = self._generate_markdown(project, knowledge_graph)

        # 保存到文件
        if output_path:
            self._save_report(report, output_path)
            logger.info("报告已保存到: %s", output_path)

        return report

    def _generate_markdown(
        self,
        project: ResearchProject,
        knowledge_graph: Optional[KnowledgeGraph] = None,
    ) -> str:
        """生成 Markdown 格式报告。

        Args:
            project: 研究项目。
            knowledge_graph: 可选的知识图谱。

        Returns:
            Markdown 格式的报告字符串。
        """
        lines: List[str] = []

        # 标题
        lines.append(f"# {project.name}")
        if project.description:
            lines.append(f"\n> {project.description}")
        lines.append("")

        # 基本信息
        lines.append("## 基本信息")
        lines.append("")
        lines.append(f"- **项目 ID**: {project.id}")
        lines.append(f"- **创建时间**: {format_datetime(project.created_at)}")
        lines.append(f"- **更新时间**: {format_datetime(project.updated_at)}")
        lines.append(f"- **状态**: {project.status}")
        if project.tags:
            lines.append(f"- **标签**: {', '.join(project.tags)}")
        lines.append(f"- **来源数量**: {len(project.sources)}")
        lines.append(f"- **笔记数量**: {len(project.notes)}")
        lines.append("")

        # 研究概要
        lines.append("## 研究概要")
        lines.append("")
        all_text = self._collect_all_text(project)
        if all_text:
            summary = self.summary_generator.generate_summary(all_text, max_sentences=5)
            lines.append(summary)
        else:
            lines.append("暂无研究内容。")
        lines.append("")

        # 关键词
        if all_text:
            keywords = self.summary_generator.extract_keywords(all_text, top_n=10)
            if keywords:
                lines.append("## 关键词")
                lines.append("")
                kw_str = ", ".join(f"**{kw}** ({weight:.3f})" for kw, weight in keywords)
                lines.append(kw_str)
                lines.append("")

        # 来源列表
        if project.sources:
            lines.append("## 来源列表")
            lines.append("")
            for i, source in enumerate(project.sources, 1):
                source_type = source.get("type", "unknown")
                title = source.get("title", "无标题")
                url = source.get("url", "")
                snippet = source.get("snippet", "")
                lines.append(f"### {i}. [{title}]({url})")
                lines.append(f"- **类型**: {source_type}")
                if snippet:
                    lines.append(f"- **摘要**: {truncate_text(snippet, 200)}")
                # 显示额外元数据
                metadata = source.get("metadata", {})
                if metadata:
                    for key, value in metadata.items():
                        if isinstance(value, list):
                            value = ", ".join(str(v) for v in value)
                        lines.append(f"- **{key}**: {value}")
                lines.append("")

        # 笔记
        if project.notes:
            lines.append("## 研究笔记")
            lines.append("")
            for i, note in enumerate(project.notes, 1):
                note_type = note.get("type", "general")
                content = note.get("content", "")
                created = note.get("created_at", "")
                lines.append(f"### 笔记 {i} ({note_type})")
                if created:
                    lines.append(f"*{format_datetime(created)}*")
                lines.append("")
                lines.append(content)
                lines.append("")

        # 知识图谱
        if knowledge_graph:
            lines.append("## 知识图谱")
            lines.append("")
            stats = knowledge_graph.get_stats()
            lines.append(f"- **实体数量**: {stats['total_entities']}")
            lines.append(f"- **关系数量**: {stats['total_relations']}")

            if stats["entity_types"]:
                lines.append("")
                lines.append("### 实体类型分布")
                lines.append("")
                for etype, count in sorted(
                    stats["entity_types"].items(), key=lambda x: x[1], reverse=True
                ):
                    lines.append(f"- {etype}: {count}")

            sorted_entities = sorted(
                knowledge_graph.entities.values(),
                key=lambda e: e.frequency,
                reverse=True,
            )
            if sorted_entities:
                lines.append("")
                lines.append("### 核心实体")
                lines.append("")
                for entity in sorted_entities[:15]:
                    neighbors = knowledge_graph.get_neighbors(entity.name)
                    lines.append(
                        f"- **{entity.name}** ({entity.entity_type}, "
                        f"频率: {entity.frequency}, 关联: {len(neighbors)})"
                    )

            if knowledge_graph.relations:
                lines.append("")
                lines.append("### 实体关系")
                lines.append("")
                for source, rel_type, target in knowledge_graph.relations[:20]:
                    lines.append(f"- {source} --[{rel_type}]--> {target}")

            lines.append("")

        # 页脚
        lines.append("---")
        lines.append(f"*由 ResearchNexus 生成 | {generate_timestamp()}*")

        return "\n".join(lines)

    def _generate_html(
        self,
        project: ResearchProject,
        knowledge_graph: Optional[KnowledgeGraph] = None,
    ) -> str:
        """生成 HTML 格式报告。

        Args:
            project: 研究项目。
            knowledge_graph: 可选的知识图谱。

        Returns:
            HTML 格式的报告字符串。
        """
        # 先生成 Markdown，再转换为 HTML
        md_content = self._generate_markdown(project, knowledge_graph)
        html_body = self._markdown_to_html(md_content)

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project.name} - 研究报告</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
                         "Helvetica Neue", Arial, "Noto Sans SC", sans-serif;
            line-height: 1.8;
            color: #333;
            max-width: 900px;
            margin: 0 auto;
            padding: 40px 20px;
            background: #fafafa;
        }}
        h1 {{
            font-size: 2em;
            color: #1a1a2e;
            border-bottom: 3px solid #16213e;
            padding-bottom: 10px;
            margin-bottom: 20px;
        }}
        h2 {{
            font-size: 1.5em;
            color: #16213e;
            margin-top: 30px;
            margin-bottom: 15px;
            padding-bottom: 5px;
            border-bottom: 1px solid #e0e0e0;
        }}
        h3 {{
            font-size: 1.2em;
            color: #0f3460;
            margin-top: 20px;
            margin-bottom: 10px;
        }}
        p {{ margin-bottom: 12px; }}
        blockquote {{
            border-left: 4px solid #16213e;
            padding: 10px 20px;
            margin: 15px 0;
            background: #f0f0f0;
            color: #555;
        }}
        ul, ol {{ margin: 10px 0 10px 25px; }}
        li {{ margin-bottom: 5px; }}
        a {{ color: #0f3460; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        code {{
            background: #e8e8e8;
            padding: 2px 6px;
            border-radius: 3px;
            font-size: 0.9em;
        }}
        strong {{ color: #1a1a2e; }}
        hr {{
            border: none;
            border-top: 1px solid #ddd;
            margin: 30px 0;
        }}
        .footer {{
            text-align: center;
            color: #999;
            font-size: 0.85em;
            margin-top: 40px;
        }}
        .source-card {{
            background: white;
            border: 1px solid #e0e0e0;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 15px;
        }}
        .source-card h3 {{ margin-top: 0; }}
        .note-card {{
            background: #fffde7;
            border-left: 3px solid #ffc107;
            padding: 15px;
            margin-bottom: 15px;
            border-radius: 0 8px 8px 0;
        }}
    </style>
</head>
<body>
{html_body}
    <div class="footer">
        <p>由 ResearchNexus 生成 | {generate_timestamp()}</p>
    </div>
</body>
</html>"""
        return html

    def _generate_json(
        self,
        project: ResearchProject,
        knowledge_graph: Optional[KnowledgeGraph] = None,
    ) -> str:
        """生成 JSON 格式报告。

        Args:
            project: 研究项目。
            knowledge_graph: 可选的知识图谱。

        Returns:
            JSON 格式的报告字符串。
        """
        all_text = self._collect_all_text(project)

        report_data: Dict[str, Any] = {
            "report_info": {
                "title": project.name,
                "description": project.description,
                "generated_at": generate_timestamp(),
                "format": "json",
            },
            "project": project.to_dict(),
            "summary": "",
            "keywords": [],
            "knowledge_graph": None,
        }

        if all_text:
            report_data["summary"] = self.summary_generator.generate_summary(
                all_text, max_sentences=5
            )
            keywords = self.summary_generator.extract_keywords(all_text, top_n=10)
            report_data["keywords"] = [
                {"word": kw, "weight": round(w, 4)} for kw, w in keywords
            ]

        if knowledge_graph:
            report_data["knowledge_graph"] = knowledge_graph.to_dict()

        return json.dumps(report_data, ensure_ascii=False, indent=2)

    def _collect_all_text(self, project: ResearchProject) -> str:
        """收集项目中的所有文本内容。

        Args:
            project: 研究项目。

        Returns:
            合并后的文本字符串。
        """
        texts: List[str] = []

        for source in project.sources:
            if source.get("snippet"):
                texts.append(source["snippet"])
            if source.get("content"):
                texts.append(source["content"])

        for note in project.notes:
            if note.get("content"):
                texts.append(note["content"])

        return "\n\n".join(texts)

    def _markdown_to_html(self, md_text: str) -> str:
        """简单的 Markdown 到 HTML 转换器。

        Args:
            md_text: Markdown 格式文本。

        Returns:
            HTML 格式文本。
        """
        import re

        lines = md_text.split("\n")
        html_lines: List[str] = []
        in_list = False
        in_blockquote = False

        for line in lines:
            stripped = line.strip()

            # 关闭列表
            if in_list and not stripped.startswith("- ") and not stripped.startswith("* "):
                html_lines.append("</ul>")
                in_list = False

            # 关闭引用
            if in_blockquote and not stripped.startswith(">"):
                html_lines.append("</blockquote>")
                in_blockquote = False

            # 空行
            if not stripped:
                html_lines.append("<br>")
                continue

            # 分隔线
            if stripped == "---" or stripped == "***":
                html_lines.append("<hr>")
                continue

            # 标题
            if stripped.startswith("### "):
                html_lines.append(f"<h3>{self._inline_md_to_html(stripped[4:])}</h3>")
                continue
            if stripped.startswith("## "):
                html_lines.append(f"<h2>{self._inline_md_to_html(stripped[3:])}</h2>")
                continue
            if stripped.startswith("# "):
                html_lines.append(f"<h1>{self._inline_md_to_html(stripped[2:])}</h1>")
                continue

            # 引用
            if stripped.startswith("> "):
                if not in_blockquote:
                    html_lines.append("<blockquote>")
                    in_blockquote = True
                html_lines.append(f"<p>{self._inline_md_to_html(stripped[2:])}</p>")
                continue

            # 列表
            if stripped.startswith("- ") or stripped.startswith("* "):
                if not in_list:
                    html_lines.append("<ul>")
                    in_list = True
                content = stripped[2:]
                html_lines.append(f"<li>{self._inline_md_to_html(content)}</li>")
                continue

            # 普通段落
            html_lines.append(f"<p>{self._inline_md_to_html(stripped)}</p>")

        if in_list:
            html_lines.append("</ul>")
        if in_blockquote:
            html_lines.append("</blockquote>")

        return "\n".join(html_lines)

    def _inline_md_to_html(self, text: str) -> str:
        """转换行内 Markdown 标记为 HTML。

        Args:
            text: 包含 Markdown 标记的文本。

        Returns:
            HTML 格式文本。
        """
        import re

        # 粗体
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        # 斜体
        text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
        # 行内代码
        text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
        # 链接
        text = re.sub(
            r"\[(.+?)\]\((.+?)\)",
            r'<a href="\2">\1</a>',
            text,
        )

        return text

    def _save_report(self, content: str, filepath: str) -> bool:
        """保存报告到文件。

        Args:
            content: 报告内容。
            filepath: 输出文件路径。

        Returns:
            保存成功返回 True，失败返回 False。
        """
        try:
            path = Path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            return True
        except IOError as e:
            logger.error("保存报告失败: %s", e)
            return False

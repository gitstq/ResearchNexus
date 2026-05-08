"""ResearchNexus 研究项目管理模块。

管理研究项目的创建、编辑、来源管理和笔记功能。
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from research_nexus.utils.helpers import (
    ensure_directory,
    generate_id,
    generate_timestamp,
    safe_json_dump,
    safe_json_load,
)
from research_nexus.utils.logger import get_logger

logger = get_logger(__name__)


class ResearchProject:
    """研究项目数据结构。

    Attributes:
        name: 项目名称。
        description: 项目描述。
        created_at: 创建时间。
        updated_at: 最后更新时间。
        sources: 来源列表。
        notes: 笔记列表。
        tags: 标签列表。
        status: 项目状态。
        metadata: 额外元数据。
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        project_id: Optional[str] = None,
    ) -> None:
        """初始化研究项目。

        Args:
            name: 项目名称。
            description: 项目描述，默认为空。
            project_id: 项目 ID。如果为 None，自动生成。
        """
        self.id: str = project_id or generate_id(name)
        self.name: str = name
        self.description: str = description
        self.created_at: str = generate_timestamp()
        self.updated_at: str = self.created_at
        self.sources: List[Dict[str, Any]] = []
        self.notes: List[Dict[str, Any]] = []
        self.tags: List[str] = []
        self.status: str = "active"
        self.metadata: Dict[str, Any] = {}

    def add_source(
        self,
        title: str,
        url: str,
        source_type: str = "web",
        snippet: str = "",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """添加来源到项目。

        Args:
            title: 来源标题。
            url: 来源 URL。
            source_type: 来源类型，默认为 'web'。
            snippet: 来源摘要，默认为空。
            metadata: 额外元数据，默认为 None。

        Returns:
            添加的来源字典。
        """
        source = {
            "id": generate_id(f"{title}{url}"),
            "title": title,
            "url": url,
            "type": source_type,
            "snippet": snippet,
            "metadata": metadata or {},
            "added_at": generate_timestamp(),
        }
        self.sources.append(source)
        self.updated_at = generate_timestamp()
        logger.info("已添加来源: %s", title)
        return source

    def remove_source(self, source_id: str) -> bool:
        """从项目中移除来源。

        Args:
            source_id: 来源 ID。

        Returns:
            移除成功返回 True，不存在返回 False。
        """
        original_len = len(self.sources)
        self.sources = [s for s in self.sources if s.get("id") != source_id]
        if len(self.sources) < original_len:
            self.updated_at = generate_timestamp()
            logger.info("已移除来源: %s", source_id)
            return True
        return False

    def add_note(self, content: str, note_type: str = "general") -> Dict[str, Any]:
        """添加笔记到项目。

        Args:
            content: 笔记内容。
            note_type: 笔记类型，默认为 'general'。

        Returns:
            添加的笔记字典。
        """
        note = {
            "id": generate_id(content),
            "content": content,
            "type": note_type,
            "created_at": generate_timestamp(),
        }
        self.notes.append(note)
        self.updated_at = generate_timestamp()
        logger.info("已添加笔记 (类型: %s)", note_type)
        return note

    def remove_note(self, note_id: str) -> bool:
        """从项目中移除笔记。

        Args:
            note_id: 笔记 ID。

        Returns:
            移除成功返回 True，不存在返回 False。
        """
        original_len = len(self.notes)
        self.notes = [n for n in self.notes if n.get("id") != note_id]
        if len(self.notes) < original_len:
            self.updated_at = generate_timestamp()
            logger.info("已移除笔记: %s", note_id)
            return True
        return False

    def add_tag(self, tag: str) -> None:
        """添加标签到项目。

        Args:
            tag: 标签名称。
        """
        if tag not in self.tags:
            self.tags.append(tag)
            self.updated_at = generate_timestamp()

    def set_status(self, status: str) -> None:
        """设置项目状态。

        Args:
            status: 项目状态（active, paused, completed, archived）。
        """
        valid_statuses = {"active", "paused", "completed", "archived"}
        if status in valid_statuses:
            self.status = status
            self.updated_at = generate_timestamp()
        else:
            logger.warning("无效的项目状态: %s", status)

    def to_dict(self) -> Dict[str, Any]:
        """将项目转换为字典。

        Returns:
            项目数据字典。
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "sources": self.sources,
            "notes": self.notes,
            "tags": self.tags,
            "status": self.status,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ResearchProject":
        """从字典创建研究项目。

        Args:
            data: 项目数据字典。

        Returns:
            ResearchProject 实例。
        """
        project = cls(
            name=data.get("name", ""),
            description=data.get("description", ""),
            project_id=data.get("id"),
        )
        project.created_at = data.get("created_at", generate_timestamp())
        project.updated_at = data.get("updated_at", generate_timestamp())
        project.sources = data.get("sources", [])
        project.notes = data.get("notes", [])
        project.tags = data.get("tags", [])
        project.status = data.get("status", "active")
        project.metadata = data.get("metadata", {})
        return project


class ProjectManager:
    """研究项目管理器。

    管理研究项目的创建、存储、检索和删除。

    Attributes:
        projects_dir: 项目存储目录。
    """

    def __init__(self, projects_dir: Optional[str] = None) -> None:
        """初始化项目管理器。

        Args:
            projects_dir: 项目存储目录。如果为 None，使用默认路径。
        """
        if projects_dir:
            self.projects_dir = Path(projects_dir)
        else:
            self.projects_dir = Path.home() / ".research_nexus" / "projects"
        ensure_directory(self.projects_dir)

    def create_project(
        self, name: str, description: str = ""
    ) -> ResearchProject:
        """创建新的研究项目。

        Args:
            name: 项目名称。
            description: 项目描述，默认为空。

        Returns:
            创建的 ResearchProject 实例。
        """
        project = ResearchProject(name=name, description=description)
        self._save_project(project)
        logger.info("已创建研究项目: %s (ID: %s)", name, project.id)
        return project

    def get_project(self, name: str) -> Optional[ResearchProject]:
        """获取研究项目。

        Args:
            name: 项目名称。

        Returns:
            ResearchProject 实例，不存在返回 None。
        """
        filepath = self._get_project_path(name)
        data = safe_json_load(filepath)
        if data is None:
            return None
        return ResearchProject.from_dict(data)

    def list_projects(self) -> List[Dict[str, Any]]:
        """列出所有研究项目。

        Returns:
            项目信息列表。
        """
        projects: List[Dict[str, Any]] = []

        for filepath in sorted(self.projects_dir.glob("*.json")):
            data = safe_json_load(filepath)
            if data:
                projects.append({
                    "name": data.get("name", filepath.stem),
                    "description": data.get("description", ""),
                    "status": data.get("status", "active"),
                    "sources_count": len(data.get("sources", [])),
                    "notes_count": len(data.get("notes", [])),
                    "tags": data.get("tags", []),
                    "created_at": data.get("created_at", ""),
                    "updated_at": data.get("updated_at", ""),
                })

        return projects

    def delete_project(self, name: str) -> bool:
        """删除研究项目。

        Args:
            name: 项目名称。

        Returns:
            删除成功返回 True，不存在返回 False。
        """
        filepath = self._get_project_path(name)
        if not filepath.exists():
            logger.warning("项目不存在: %s", name)
            return False

        try:
            filepath.unlink()
            logger.info("已删除研究项目: %s", name)
            return True
        except IOError as e:
            logger.error("删除项目失败: %s", e)
            return False

    def project_exists(self, name: str) -> bool:
        """检查项目是否存在。

        Args:
            name: 项目名称。

        Returns:
            存在返回 True，否则返回 False。
        """
        return self._get_project_path(name).exists()

    def add_source_to_project(
        self,
        project_name: str,
        title: str,
        url: str,
        source_type: str = "web",
        snippet: str = "",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        """添加来源到指定项目。

        Args:
            project_name: 项目名称。
            title: 来源标题。
            url: 来源 URL。
            source_type: 来源类型，默认为 'web'。
            snippet: 来源摘要，默认为空。
            metadata: 额外元数据，默认为 None。

        Returns:
            添加的来源字典，项目不存在返回 None。
        """
        project = self.get_project(project_name)
        if not project:
            logger.warning("项目不存在: %s", project_name)
            return None

        source = project.add_source(
            title=title,
            url=url,
            source_type=source_type,
            snippet=snippet,
            metadata=metadata,
        )
        self._save_project(project)
        return source

    def add_note_to_project(
        self,
        project_name: str,
        content: str,
        note_type: str = "general",
    ) -> Optional[Dict[str, Any]]:
        """添加笔记到指定项目。

        Args:
            project_name: 项目名称。
            content: 笔记内容。
            note_type: 笔记类型，默认为 'general'。

        Returns:
            添加的笔记字典，项目不存在返回 None。
        """
        project = self.get_project(project_name)
        if not project:
            logger.warning("项目不存在: %s", project_name)
            return None

        note = project.add_note(content=content, note_type=note_type)
        self._save_project(project)
        return note

    def _get_project_path(self, name: str) -> Path:
        """获取项目文件路径。

        Args:
            name: 项目名称。

        Returns:
            项目文件的 Path 对象。
        """
        import re
        safe_name = re.sub(r"[^\w\-]", "_", name)
        safe_name = re.sub(r"_+", "_", safe_name).strip("_")
        return self.projects_dir / f"{safe_name}.json"

    def _save_project(self, project: ResearchProject) -> bool:
        """保存项目到文件。

        Args:
            project: 研究项目实例。

        Returns:
            保存成功返回 True，失败返回 False。
        """
        filepath = self._get_project_path(project.name)
        return safe_json_dump(project.to_dict(), filepath)

    def display_projects(self) -> str:
        """生成项目列表的可读字符串。

        Returns:
            格式化的项目列表字符串。
        """
        projects = self.list_projects()

        if not projects:
            return "没有找到研究项目。使用 'research-nexus project create <name>' 创建新项目。"

        lines = ["研究项目列表", "=" * 60]
        for proj in projects:
            status_icon = {"active": "[进行中]", "paused": "[暂停]", "completed": "[已完成]", "archived": "[已归档]"}
            status_str = status_icon.get(proj["status"], proj["status"])
            lines.append(f"\n  {status_str} {proj['name']}")
            if proj["description"]:
                lines.append(f"    描述: {proj['description']}")
            lines.append(f"    来源: {proj['sources_count']} | 笔记: {proj['notes_count']}")
            if proj["tags"]:
                lines.append(f"    标签: {', '.join(proj['tags'])}")
            lines.append(f"    更新: {proj['updated_at']}")

        return "\n".join(lines)

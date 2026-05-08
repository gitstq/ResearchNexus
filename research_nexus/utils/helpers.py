"""ResearchNexus 辅助函数模块。

提供项目中常用的通用辅助函数。
"""

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


def ensure_directory(path: Union[str, Path]) -> Path:
    """确保目录存在，如果不存在则创建。

    Args:
        path: 目录路径。

    Returns:
        Path 对象，指向已确认存在的目录。
    """
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def generate_id(text: str) -> str:
    """基于文本内容生成唯一标识符。

    使用 SHA-256 哈希算法生成短 ID。

    Args:
        text: 用于生成 ID 的文本内容。

    Returns:
        16 字符的十六进制字符串 ID。
    """
    hash_obj = hashlib.sha256(text.encode("utf-8"))
    return hash_obj.hexdigest()[:16]


def generate_timestamp() -> str:
    """生成 ISO 格式的时间戳字符串。

    Returns:
        当前时间的 ISO 格式字符串，如 '2024-01-15T10:30:00'。
    """
    return datetime.now().isoformat(timespec="seconds")


def format_datetime(dt_str: str) -> str:
    """将 ISO 格式时间戳格式化为易读的日期时间字符串。

    Args:
        dt_str: ISO 格式的时间戳字符串。

    Returns:
        格式化后的日期时间字符串，如 '2024-01-15 10:30:00'。
    """
    try:
        dt = datetime.fromisoformat(dt_str)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return dt_str


def truncate_text(text: str, max_length: int = 200, suffix: str = "...") -> str:
    """截断文本到指定最大长度。

    Args:
        text: 原始文本。
        max_length: 最大字符长度，默认为 200。
        suffix: 截断后添加的后缀，默认为 '...'。

    Returns:
        截断后的文本，如果原文不超过最大长度则返回原文。
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def safe_json_loads(text: str) -> Optional[Any]:
    """安全地解析 JSON 字符串。

    Args:
        text: JSON 格式的字符串。

    Returns:
        解析后的 Python 对象，解析失败返回 None。
    """
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None


def safe_json_dump(data: Any, filepath: Union[str, Path], indent: int = 2) -> bool:
    """安全地将数据序列化为 JSON 文件。

    Args:
        data: 要序列化的 Python 对象。
        filepath: 目标文件路径。
        indent: JSON 缩进空格数，默认为 2。

    Returns:
        成功返回 True，失败返回 False。
    """
    try:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=indent, ensure_ascii=False, default=str)
        return True
    except (IOError, TypeError, ValueError):
        return False


def safe_json_load(filepath: Union[str, Path]) -> Optional[Any]:
    """安全地从 JSON 文件加载数据。

    Args:
        filepath: JSON 文件路径。

    Returns:
        加载的 Python 对象，失败返回 None。
    """
    try:
        path = Path(filepath)
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (IOError, json.JSONDecodeError):
        return None


def count_words(text: str) -> int:
    """统计文本中的单词/词数量。

    同时支持中文和英文文本的词数统计。

    Args:
        text: 输入文本。

    Returns:
        文本中的词数。
    """
    if not text:
        return 0
    # 统计中文字符
    chinese_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    # 统计英文单词
    english_words = len(re.findall(r"[a-zA-Z]+", text))
    return chinese_chars + english_words


def normalize_url(url: str) -> str:
    """规范化 URL，去除末尾斜杠和查询参数片段。

    Args:
        url: 原始 URL。

    Returns:
        规范化后的 URL。
    """
    url = url.strip()
    url = url.rstrip("/")
    return url.split("#")[0].split("?")[0]


def merge_dicts(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """深度合并两个字典，override 中的值覆盖 base 中的值。

    Args:
        base: 基础字典。
        override: 覆盖字典。

    Returns:
        合并后的新字典。
    """
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_dicts(result[key], value)
        else:
            result[key] = value
    return result


def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
    """将列表分割为指定大小的块。

    Args:
        lst: 原始列表。
        chunk_size: 每个块的大小。

    Returns:
        包含所有块的列表。

    Raises:
        ValueError: 如果 chunk_size 小于 1。
    """
    if chunk_size < 1:
        raise ValueError("chunk_size must be at least 1")
    return [lst[i : i + chunk_size] for i in range(0, len(lst), chunk_size)]

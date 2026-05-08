"""ResearchNexus 日志工具模块。

提供统一的日志记录功能，支持控制台输出和文件日志。
"""

import logging
import sys
from pathlib import Path
from typing import Optional


def setup_logger(
    name: str = "research_nexus",
    level: int = logging.INFO,
    log_file: Optional[str] = None,
    format_string: Optional[str] = None,
) -> logging.Logger:
    """创建并配置日志记录器。

    Args:
        name: 日志记录器名称。
        level: 日志级别，默认为 INFO。
        log_file: 可选的日志文件路径。如果提供，日志将同时输出到文件。
        format_string: 自定义日志格式字符串。如果为 None，使用默认格式。

    Returns:
        配置好的 logging.Logger 实例。
    """
    if format_string is None:
        format_string = "[%(asctime)s] %(levelname)s [%(name)s.%(funcName)s:%(lineno)d] %(message)s"

    logger = logging.getLogger(name)
    logger.setLevel(level)

    # 避免重复添加 handler
    if logger.handlers:
        return logger

    formatter = logging.Formatter(format_string, datefmt="%Y-%m-%d %H:%M:%S")

    # 控制台 handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件 handler（可选）
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str = "research_nexus") -> logging.Logger:
    """获取已配置的日志记录器。

    如果日志记录器尚未配置，将使用默认配置创建。

    Args:
        name: 日志记录器名称。

    Returns:
        logging.Logger 实例。
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        return setup_logger(name)
    return logger

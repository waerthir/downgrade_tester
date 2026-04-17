"""`.env` 文件加载工具。"""

from __future__ import annotations

import os
import pathlib


def load_dotenv(
    path: pathlib.Path | None = None,
    *,
    override: bool = False,
) -> pathlib.Path | None:
    """加载 `.env` 文件中的环境变量。

    Args:
        path: `.env` 文件路径。省略时默认读取项目根目录下的 `.env`。
        override: 是否覆盖已存在的环境变量。

    Returns:
        成功加载时返回 `.env` 的路径；文件不存在时返回 `None`。
    """

    dotenv_path = path or _default_dotenv_path()
    if not dotenv_path.exists():
        return None

    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        if not key:
            continue

        value = _strip_quotes(value.strip())
        if override or key not in os.environ:
            os.environ[key] = value

    return dotenv_path


def _default_dotenv_path() -> pathlib.Path:
    """返回项目根目录下的 `.env` 路径。"""

    return pathlib.Path(__file__).resolve().parents[2] / ".env"


def _strip_quotes(value: str) -> str:
    """移除成对包裹的引号。

    Args:
        value: 原始环境变量值。

    Returns:
        去掉首尾同类引号后的值。
    """

    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value

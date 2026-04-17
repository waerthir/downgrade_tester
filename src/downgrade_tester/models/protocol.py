"""模型入口协议。"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from downgrade_tester.core.prompt_builder import ModelRequest


class ModelAdapter(Protocol):
    """模型入口协议。"""

    def complete(self, request: ModelRequest) -> str:
        """根据请求返回模型原始文本响应。

        Args:
            request: 发给模型的请求对象。

        Returns:
            模型返回的原始文本。
        """

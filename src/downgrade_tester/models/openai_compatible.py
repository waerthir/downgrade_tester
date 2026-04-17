"""OpenAI 兼容模型适配器与测试适配器。"""

from __future__ import annotations

import json
from dataclasses import dataclass

from downgrade_tester.core.checkpoints import normalize_json_value
from downgrade_tester.core.json_types import JsonValue
from downgrade_tester.core.prompt_builder import ModelRequest
from downgrade_tester.core.schemas import CheckpointRecord, TruthResult
from downgrade_tester.models.client import OpenAICompatibleClient


@dataclass(frozen=True, slots=True)
class StaticResponseAdapter:
    """始终返回固定原始响应的测试适配器。"""

    raw_response: str

    def complete(self, request: ModelRequest) -> str:
        """返回预设响应。

        Args:
            request: 模型请求对象。

        Returns:
            预设的原始响应文本。
        """

        del request
        return self.raw_response


class MockAdapterLookupError(KeyError):
    """Mock 适配器未找到对应响应时抛出的异常。"""


class MockModelAdapter:
    """根据 `case_id + seed` 回放预设轨迹的 mock 适配器。"""

    def __init__(self) -> None:
        """初始化空响应表。"""

        self._responses: dict[tuple[str, int], str] = {}

    def register_raw(self, case_id: str, seed: int, raw_response: str) -> None:
        """注册某个 case 和 seed 对应的原始响应。

        Args:
            case_id: case 标识。
            seed: 本次运行的 seed。
            raw_response: 要返回的原始响应文本。
        """

        self._responses[(case_id, seed)] = raw_response

    def register_trace(
        self,
        case_id: str,
        seed: int,
        checkpoints: tuple[CheckpointRecord, ...],
        corrupt_at_index: int | None = None,
        corrupt_value: JsonValue | None = None,
    ) -> None:
        """根据轨迹注册一个响应。

        Args:
            case_id: case 标识。
            seed: 本次运行的 seed。
            checkpoints: 要返回的轨迹。
            corrupt_at_index: 若提供，则把该位置的值故意改错。
            corrupt_value: 当 `corrupt_at_index` 提供时，用于替换的新值。

        Raises:
            IndexError: 当篡改位置越界时抛出。
            ValueError: 当声明要篡改但没有给出替换值时抛出。
        """

        serialized_checkpoints = [
            {"id": record.checkpoint_id, "value": record.value}
            for record in checkpoints
        ]

        if corrupt_at_index is not None:
            if not 0 <= corrupt_at_index < len(serialized_checkpoints):
                raise IndexError("corrupt_at_index is outside the checkpoint range.")
            if corrupt_value is None:
                raise ValueError("corrupt_value is required when corrupt_at_index is set.")
            serialized_checkpoints[corrupt_at_index] = {
                "id": serialized_checkpoints[corrupt_at_index]["id"],
                "value": normalize_json_value(corrupt_value),
            }

        self.register_raw(
            case_id=case_id,
            seed=seed,
            raw_response=json.dumps(
                {"checkpoints": serialized_checkpoints},
                ensure_ascii=False,
            ),
        )

    def register_truth(
        self,
        truth_result: TruthResult,
        corrupt_at_index: int | None = None,
        corrupt_value: JsonValue | None = None,
    ) -> None:
        """根据真实执行结果注册响应。

        Args:
            truth_result: 真实执行结果。
            corrupt_at_index: 若提供，则把该位置的值故意改错。
            corrupt_value: 当 `corrupt_at_index` 提供时，用于替换的新值。
        """

        self.register_trace(
            case_id=truth_result.prepared_case.case_id,
            seed=truth_result.prepared_case.seed,
            checkpoints=truth_result.checkpoints,
            corrupt_at_index=corrupt_at_index,
            corrupt_value=corrupt_value,
        )

    def complete(self, request: ModelRequest) -> str:
        """返回当前请求对应的 mock 响应。

        Args:
            request: 模型请求对象。

        Returns:
            预设的原始响应文本。

        Raises:
            MockAdapterLookupError: 当不存在对应注册项时抛出。
        """

        key = (request.case_id, request.seed)
        if key not in self._responses:
            raise MockAdapterLookupError(
                f"No mock response registered for case_id={request.case_id!r}, "
                f"seed={request.seed}."
            )
        return self._responses[key]


@dataclass(frozen=True, slots=True)
class OpenAICompatibleAdapter:
    """OpenAI 兼容接口的模型适配器。"""

    client: OpenAICompatibleClient

    def complete(self, request: ModelRequest) -> str:
        """发送请求并提取模型输出文本。

        Args:
            request: 模型请求对象。

        Returns:
            模型返回的原始文本。
        """

        response_body = self.client.chat_json(
            system_prompt=request.system_prompt,
            user_prompt=request.user_prompt,
        )
        if response_body is None:
            raise ValueError("API key is missing, so the model request cannot be sent.")
        return self._extract_output_text(response_body)

    @classmethod
    def _extract_output_text(cls, payload: object) -> str:
        """从 OpenAI 兼容响应体中提取文本。

        Args:
            payload: 响应体 JSON。

        Returns:
            提取出的文本内容。

        Raises:
            ValueError: 当响应体中找不到可用文本时抛出。
        """

        if isinstance(payload, dict) and "checkpoints" in payload:
            return json.dumps(payload, ensure_ascii=False)

        if isinstance(payload, dict):
            output_text = payload.get("output_text")
            if isinstance(output_text, str) and output_text.strip():
                return output_text

            choices = payload.get("choices")
            if isinstance(choices, list) and choices:
                first_choice = choices[0]
                if isinstance(first_choice, dict):
                    message = first_choice.get("message")
                    text = cls._collect_text(message)
                    if text:
                        return text

            output = payload.get("output")
            text = cls._collect_text(output)
            if text:
                return text

        raise ValueError("No usable text content was found in the model response.")

    @classmethod
    def _collect_text(cls, node: object) -> str:
        """递归提取嵌套响应节点中的文本。

        Args:
            node: 任意 JSON 节点。

        Returns:
            当前节点中提取到的文本内容。
        """

        if isinstance(node, str):
            return node

        if isinstance(node, list):
            parts = [part for item in node if (part := cls._collect_text(item))]
            return "\n".join(parts)

        if isinstance(node, dict):
            if "text" in node:
                return cls._collect_text(node["text"])
            if "content" in node:
                return cls._collect_text(node["content"])
            if "message" in node:
                return cls._collect_text(node["message"])

        return ""

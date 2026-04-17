"""Checkpoint 记录与 JSON 归一化工具。"""

from __future__ import annotations

import json
from copy import deepcopy

from downgrade_tester.core.json_types import JsonValue
from downgrade_tester.core.schemas import CheckpointRecord


class CheckpointError(ValueError):
    """Checkpoint 数据不满足严格 JSON 约束时抛出的异常。"""


def normalize_json_value(value: object) -> JsonValue:
    """把 Python 值归一化为严格 JSON 值。

    Args:
        value: 需要归一化的 Python 值。

    Returns:
        归一化后的 JSON 值。

    Raises:
        CheckpointError: 当值无法被安全序列化为严格 JSON 时抛出。
    """

    try:
        serialized = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise CheckpointError(f"Checkpoint value is not strict JSON: {exc}") from exc

    return json.loads(serialized)


class CheckpointCollector:
    """在真实执行期间收集轨迹事件。"""

    def __init__(self) -> None:
        """初始化空的轨迹收集器。"""

        self._records: list[CheckpointRecord] = []

    def record(self, checkpoint_id: str, value: object) -> None:
        """记录一个 checkpoint 事件。

        Args:
            checkpoint_id: 事件名称。
            value: 事件对应的值。

        Raises:
            CheckpointError: 当名称或值不合法时抛出。
        """

        if not checkpoint_id:
            raise CheckpointError("Checkpoint id must be a non-empty string.")

        if not isinstance(checkpoint_id, str):
            raise CheckpointError("Checkpoint id must be a string.")

        normalized_value = normalize_json_value(deepcopy(value))
        self._records.append(
            CheckpointRecord(checkpoint_id=checkpoint_id, value=normalized_value)
        )

    def freeze(self) -> tuple[CheckpointRecord, ...]:
        """冻结并返回当前收集到的轨迹。

        Returns:
            当前所有记录构成的不可变元组。
        """

        return tuple(self._records)

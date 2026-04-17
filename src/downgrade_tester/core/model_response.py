"""模型响应解析。"""

from __future__ import annotations

import json

from downgrade_tester.core.checkpoints import CheckpointError, normalize_json_value
from downgrade_tester.core.schemas import CheckpointRecord, ModelResult


def parse_model_response(raw_response: str) -> ModelResult:
    """把模型原始响应解析成 `ModelResult`。

    当前实现依赖固定 JSON 协议，不再保留独立的 parser 对象。

    Args:
        raw_response: 模型原始响应文本。

    Returns:
        解析后的模型结果。
    """

    try:
        payload = json.loads(raw_response)
    except json.JSONDecodeError as exc:
        return ModelResult(
            raw_response=raw_response,
            checkpoints=(),
            error=f"Response is not valid JSON: {exc}",
        )

    try:
        checkpoints = _extract_checkpoints(payload)
    except (TypeError, ValueError, CheckpointError) as exc:
        return ModelResult(
            raw_response=raw_response,
            checkpoints=(),
            error=f"Response schema is invalid: {exc}",
        )

    return ModelResult(
        raw_response=raw_response,
        checkpoints=checkpoints,
        error=None,
    )


def _extract_checkpoints(payload: object) -> tuple[CheckpointRecord, ...]:
    """从响应 JSON 中提取轨迹。"""

    if isinstance(payload, dict):
        raw_checkpoints = payload.get("checkpoints")
    else:
        raise TypeError("Top-level JSON must be an object with a checkpoints key.")

    if not isinstance(raw_checkpoints, list):
        raise TypeError("checkpoints must be a list.")

    records: list[CheckpointRecord] = []
    for item in raw_checkpoints:
        if not isinstance(item, dict):
            raise ValueError("Each checkpoint entry must be an object.")

        checkpoint_id = item.get("id")
        if not isinstance(checkpoint_id, str) or not checkpoint_id:
            raise ValueError("Each checkpoint entry must contain a non-empty id.")

        if "value" not in item:
            raise ValueError("Each checkpoint entry must contain a value.")

        records.append(
            CheckpointRecord(
                checkpoint_id=checkpoint_id,
                value=normalize_json_value(item["value"]),
            )
        )

    return tuple(records)

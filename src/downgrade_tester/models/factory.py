"""模型适配器工厂。"""

from __future__ import annotations

import os

from downgrade_tester.models.client import OpenAICompatibleClient
from downgrade_tester.models.openai_compatible import OpenAICompatibleAdapter
from downgrade_tester.models.protocol import ModelAdapter


def build_model_adapter(
    provider: str = "openai_compatible",
    *,
    base_url: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
    api_mode: str | None = None,
    timeout_seconds: int | None = None,
    temperature: float | None = None,
    reasoning_effort: str | None = None,
) -> ModelAdapter:
    """根据 provider 构造模型适配器。

    Args:
        provider: 模型 provider 名称。
        base_url: 接口地址。
        api_key: API key。
        model: 模型名。
        api_mode: OpenAI 兼容模式。
        timeout_seconds: 超时时间。
        temperature: 温度参数。
        reasoning_effort: 推理强度。

    Returns:
        构造好的模型适配器。

    Raises:
        ValueError: 当 provider 不受支持时抛出。
    """

    if provider != "openai_compatible":
        raise ValueError(f"Unsupported model provider: {provider!r}")

    client = OpenAICompatibleClient(
        base_url=base_url or "https://cf.cuylerchen.uk/openai",
        api_key=api_key or "",
        model=model or "gpt-5.4",
        api_mode=api_mode or "responses",
        timeout_seconds=timeout_seconds or 180,
        temperature=0.0 if temperature is None else temperature,
        reasoning_effort=reasoning_effort or "high",
    )
    return OpenAICompatibleAdapter(client=client)


def build_model_adapter_from_env() -> ModelAdapter:
    """根据环境变量构造模型适配器。

    Returns:
        构造好的模型适配器。
    """

    return build_model_adapter(
        provider=os.getenv("DOWNGRADE_TESTER_MODEL_PROVIDER", "openai_compatible"),
        base_url=os.getenv("DOWNGRADE_TESTER_BASE_URL"),
        api_key=os.getenv("DOWNGRADE_TESTER_API_KEY"),
        model=os.getenv("DOWNGRADE_TESTER_MODEL"),
        api_mode=os.getenv("DOWNGRADE_TESTER_API_MODE"),
        timeout_seconds=_read_int_env("DOWNGRADE_TESTER_TIMEOUT_SECONDS"),
        temperature=_read_float_env("DOWNGRADE_TESTER_TEMPERATURE"),
        reasoning_effort=os.getenv("DOWNGRADE_TESTER_REASONING_EFFORT"),
    )


def _read_int_env(name: str) -> int | None:
    """读取整数环境变量。"""

    value = os.getenv(name)
    return None if value is None else int(value)


def _read_float_env(name: str) -> float | None:
    """读取浮点环境变量。"""

    value = os.getenv(name)
    return None if value is None else float(value)

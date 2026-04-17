"""模型接入层。"""

from downgrade_tester.models.factory import build_model_adapter, build_model_adapter_from_env
from downgrade_tester.models.protocol import ModelAdapter
from downgrade_tester.models.client import OpenAICompatibleClient
from downgrade_tester.models.openai_compatible import (
    MockAdapterLookupError,
    MockModelAdapter,
    OpenAICompatibleAdapter,
    StaticResponseAdapter,
)

__all__ = [
    "build_model_adapter",
    "build_model_adapter_from_env",
    "MockAdapterLookupError",
    "MockModelAdapter",
    "ModelAdapter",
    "OpenAICompatibleAdapter",
    "OpenAICompatibleClient",
    "StaticResponseAdapter",
]

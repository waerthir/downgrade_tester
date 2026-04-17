"""核心数据结构与单次运行主流程。"""

from downgrade_tester.core.checkpoints import (
    CheckpointCollector,
    CheckpointError,
    normalize_json_value,
)
from downgrade_tester.core.executor import SingleRunExecutor
from downgrade_tester.core.json_types import JsonPrimitive, JsonValue
from downgrade_tester.core.model_response import parse_model_response
from downgrade_tester.core.prompt_builder import ModelRequest, PromptBuilder
from downgrade_tester.core.schemas import (
    CheckpointRecord,
    EvaluationResult,
    ModelResult,
    PreparedCase,
    ScoreResult,
    TruthResult,
)
from downgrade_tester.core.task import SingleRunTask
from downgrade_tester.core.truth_runner import TruthRunner

__all__ = [
    "CheckpointCollector",
    "CheckpointError",
    "CheckpointRecord",
    "EvaluationResult",
    "JsonPrimitive",
    "JsonValue",
    "ModelRequest",
    "ModelResult",
    "PreparedCase",
    "PromptBuilder",
    "ScoreResult",
    "SingleRunExecutor",
    "SingleRunTask",
    "TruthResult",
    "TruthRunner",
    "normalize_json_value",
    "parse_model_response",
]

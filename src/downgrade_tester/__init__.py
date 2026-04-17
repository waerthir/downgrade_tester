"""基于动态执行轨迹的单次评测框架。"""

from downgrade_tester.env import load_dotenv

load_dotenv()

from downgrade_tester.core import (
    CheckpointCollector,
    CheckpointError,
    CheckpointRecord,
    EvaluationResult,
    JsonPrimitive,
    JsonValue,
    ModelRequest,
    ModelResult,
    PreparedCase,
    PromptBuilder,
    ScoreResult,
    SingleRunExecutor,
    SingleRunTask,
    TruthResult,
    TruthRunner,
    normalize_json_value,
    parse_model_response,
)
from downgrade_tester.cases.base import CaseSpec
from downgrade_tester.cases.builtin.arithmetic_path import build_arithmetic_path_case
from downgrade_tester.models.factory import build_model_adapter, build_model_adapter_from_env
from downgrade_tester.models.protocol import ModelAdapter
from downgrade_tester.models.client import OpenAICompatibleClient
from downgrade_tester.models.openai_compatible import (
    MockAdapterLookupError,
    MockModelAdapter,
    OpenAICompatibleAdapter,
    StaticResponseAdapter,
)
from downgrade_tester.reporting.artifact_store import ArtifactStore
from downgrade_tester.scorers.factory import build_scorer, build_scorer_from_env
from downgrade_tester.scorers.protocol import Scorer, build_step_matches
from downgrade_tester.scorers.sequence import SequenceScorer

__all__ = [
    "ArtifactStore",
    "CaseSpec",
    "CheckpointCollector",
    "CheckpointError",
    "CheckpointRecord",
    "EvaluationResult",
    "JsonPrimitive",
    "JsonValue",
    "load_dotenv",
    "build_model_adapter",
    "build_model_adapter_from_env",
    "build_scorer",
    "build_scorer_from_env",
    "build_step_matches",
    "parse_model_response",
    "ModelAdapter",
    "ModelRequest",
    "ModelResult",
    "MockAdapterLookupError",
    "MockModelAdapter",
    "OpenAICompatibleAdapter",
    "OpenAICompatibleClient",
    "PreparedCase",
    "PromptBuilder",
    "ScoreResult",
    "Scorer",
    "SequenceScorer",
    "SingleRunExecutor",
    "SingleRunTask",
    "StaticResponseAdapter",
    "TruthResult",
    "TruthRunner",
    "build_arithmetic_path_case",
    "normalize_json_value",
]

"""应用装配。"""

from __future__ import annotations

import pathlib
from dataclasses import dataclass

from downgrade_tester.cases import build_arithmetic_path_case
from downgrade_tester.core.executor import SingleRunExecutor
from downgrade_tester.core.task import SingleRunTask
from downgrade_tester.models.factory import build_model_adapter_from_env
from downgrade_tester.reporting.artifact_store import ArtifactStore
from downgrade_tester.scorers.factory import build_scorer_from_env


@dataclass(frozen=True, slots=True)
class DemoContext:
    """demo 运行所需的装配结果。

    Attributes:
        task: demo 对应的单次运行任务。
        executor: 绑定好模型与评分器的执行器。
        artifact_store: 结果落盘对象。
    """

    task: SingleRunTask
    executor: SingleRunExecutor
    artifact_store: ArtifactStore


def build_demo_context(seed: int = 17) -> DemoContext:
    """构造 demo 需要的任务、执行器与落盘对象。

    Args:
        seed: demo 运行使用的 seed。

    Returns:
        demo 上下文。
    """

    task = SingleRunTask(case=build_arithmetic_path_case(), seed=seed)
    executor = SingleRunExecutor(
        model=build_model_adapter_from_env(),
        scorer=build_scorer_from_env(),
    )
    artifact_store = ArtifactStore(pathlib.Path("artifacts"))
    return DemoContext(
        task=task,
        executor=executor,
        artifact_store=artifact_store,
    )

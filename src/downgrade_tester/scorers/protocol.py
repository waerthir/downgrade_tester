"""评分器协议与轨迹比较基础函数。"""

from __future__ import annotations

from typing import Protocol

from downgrade_tester.core.schemas import ModelResult, ScoreResult, TruthResult


class Scorer(Protocol):
    """评分器协议。"""

    scorer_id: str

    def score(self, truth_result: TruthResult, model_result: ModelResult) -> ScoreResult:
        """对真值轨迹和模型轨迹进行评分。

        Args:
            truth_result: 真实执行得到的轨迹结果。
            model_result: 模型输出解析后的轨迹结果。

        Returns:
            当前评分器的评分结果。
        """


def build_step_matches(
    truth_result: TruthResult,
    model_result: ModelResult,
) -> tuple[bool, ...]:
    """按位置比较真值轨迹和模型轨迹。

    Args:
        truth_result: 真实执行得到的轨迹结果。
        model_result: 模型输出解析后的轨迹结果。

    Returns:
        一个布尔序列。每一位表示同一位置上的事件名称和值是否一致。
        若某一侧轨迹更长，多出来的位置会记为 `False`。
    """

    expected = truth_result.checkpoints
    actual = model_result.checkpoints
    comparison_length = max(len(expected), len(actual))
    return tuple(
        index < len(expected)
        and index < len(actual)
        and actual[index].checkpoint_id == expected[index].checkpoint_id
        and actual[index].value == expected[index].value
        for index in range(comparison_length)
    )

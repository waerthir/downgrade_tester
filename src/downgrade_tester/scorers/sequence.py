"""默认轨迹评分器。"""

from __future__ import annotations

from downgrade_tester.core.schemas import ModelResult, ScoreResult, TruthResult
from downgrade_tester.scorers.protocol import build_step_matches


class SequenceScorer:
    """计算整体正确率和正确前缀比例的评分器。"""

    def __init__(self, scorer_id: str = "prefix_overall_v1") -> None:
        """初始化评分器。

        Args:
            scorer_id: 评分器标识。
        """

        self.scorer_id = scorer_id

    def score(self, truth_result: TruthResult, model_result: ModelResult) -> ScoreResult:
        """计算动态轨迹的整体正确率和正确前缀比例。

        Args:
            truth_result: 真实执行得到的轨迹结果。
            model_result: 模型输出解析后的轨迹结果。

        Returns:
            包含 `overall_ratio` 和 `prefix_ratio` 的评分结果。
        """

        step_matches = build_step_matches(truth_result, model_result)
        truth_count = len(truth_result.checkpoints)
        model_count = len(model_result.checkpoints)
        comparison_length = max(truth_count, model_count)
        if comparison_length == 0:
            return ScoreResult(
                scorer_id=self.scorer_id,
                metrics={
                    "overall_ratio": 1.0,
                    "prefix_ratio": 1.0,
                },
                details={
                    "step_matches": [],
                    "matched_count": 0,
                    "prefix_count": 0,
                    "truth_checkpoint_count": 0,
                    "model_checkpoint_count": 0,
                    "comparison_length": 0,
                },
            )

        matched_count = sum(step_matches)
        prefix_count = 0
        for match in step_matches:
            if not match:
                break
            prefix_count += 1

        return ScoreResult(
            scorer_id=self.scorer_id,
            metrics={
                "overall_ratio": matched_count / comparison_length,
                "prefix_ratio": prefix_count / comparison_length,
            },
            details={
                "step_matches": list(step_matches),
                "matched_count": matched_count,
                "prefix_count": prefix_count,
                "truth_checkpoint_count": truth_count,
                "model_checkpoint_count": model_count,
                "comparison_length": comparison_length,
            },
        )

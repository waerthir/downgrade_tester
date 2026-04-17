"""单次运行执行器。"""

from __future__ import annotations

from downgrade_tester.core.model_response import parse_model_response
from downgrade_tester.core.prompt_builder import ModelRequest, PromptBuilder
from downgrade_tester.core.schemas import EvaluationResult
from downgrade_tester.core.task import SingleRunTask
from downgrade_tester.core.truth_runner import TruthRunner
from downgrade_tester.models.protocol import ModelAdapter
from downgrade_tester.scorers.protocol import Scorer
from downgrade_tester.scorers.sequence import SequenceScorer


class SingleRunExecutor:
    """执行单次任务的主流程。

    这个对象负责组合：
    - 一个模型入口
    - 一个评分器
    - 真值执行、prompt 构造和响应解析这些流程组件
    """

    def __init__(
        self,
        model: ModelAdapter,
        scorer: Scorer | None = None,
        truth_runner: TruthRunner | None = None,
        prompt_builder: PromptBuilder | None = None,
    ) -> None:
        """初始化单次运行执行器。

        Args:
            model: 当前执行器绑定的模型入口。
            scorer: 当前执行器绑定的评分器。
            truth_runner: 真实执行组件。
            prompt_builder: prompt 构造组件。
        """

        self.model = model
        self.scorer = scorer or SequenceScorer()
        self.truth_runner = truth_runner or TruthRunner()
        self.prompt_builder = prompt_builder or PromptBuilder()

    def build_request(self, task: SingleRunTask) -> ModelRequest:
        """为单次任务构造模型请求。

        Args:
            task: 要执行的单次运行任务。

        Returns:
            当前任务对应的模型请求。
        """

        prepared_case = task.prepare_case()
        return self.prompt_builder.build(prepared_case)

    def evaluate_response(
        self,
        task: SingleRunTask,
        raw_response: str,
    ) -> EvaluationResult:
        """对给定原始响应执行真值对比和评分。

        Args:
            task: 当前单次运行任务。
            raw_response: 模型返回的原始文本。

        Returns:
            单次运行的完整评测结果。
        """

        truth_result = self.truth_runner.run(task)
        model_result = parse_model_response(raw_response)
        score = self.scorer.score(truth_result, model_result)
        return EvaluationResult(
            truth_result=truth_result,
            model_result=model_result,
            score=score,
        )

    def run(self, task: SingleRunTask) -> EvaluationResult:
        """完整执行一次单次运行任务。

        Args:
            task: 要执行的单次运行任务。

        Returns:
            当前任务的评测结果。
        """

        request = self.build_request(task)
        raw_response = self.model.complete(request)
        return self.evaluate_response(task, raw_response)

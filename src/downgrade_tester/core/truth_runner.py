"""真实执行 case 并收集动态轨迹。"""

from __future__ import annotations

from downgrade_tester.core.checkpoints import CheckpointCollector
from downgrade_tester.core.schemas import TruthResult
from downgrade_tester.core.task import SingleRunTask


class TruthRunner:
    """负责执行单次任务中的真实 Python 逻辑。"""

    def run(self, task: SingleRunTask) -> TruthResult:
        """执行单次任务并收集真值轨迹。

        Args:
            task: 要执行的单次运行任务。

        Returns:
            包含真值轨迹和返回值的执行结果。
        """

        prepared_case = task.prepare_case()
        collector = CheckpointCollector()
        return_value = task.case.solver(checkpoint=collector.record, **prepared_case.inputs)
        checkpoints = collector.freeze()

        return TruthResult(
            prepared_case=prepared_case,
            checkpoints=checkpoints,
            return_value=return_value,
        )

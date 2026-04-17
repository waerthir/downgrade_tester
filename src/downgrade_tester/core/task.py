"""单次运行任务定义。"""

from __future__ import annotations

from dataclasses import dataclass

from downgrade_tester.cases.base import CaseSpec
from downgrade_tester.core.schemas import PreparedCase


@dataclass(frozen=True, slots=True)
class SingleRunTask:
    """描述一次单次评测要运行的题目和输入实例。

    Attributes:
        case: 被评测的 case 定义。
        seed: 用于生成这次具体输入的随机种子。
    """

    case: CaseSpec
    seed: int

    def prepare_case(self) -> PreparedCase:
        """生成当前任务对应的 `PreparedCase`。

        Returns:
            已经绑定具体输入的 case。
        """

        return self.case.prepare(self.seed)

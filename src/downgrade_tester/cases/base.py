"""Case 定义。"""

from __future__ import annotations

import inspect
import random
import textwrap
from collections.abc import Callable
from dataclasses import dataclass

from downgrade_tester.core.checkpoints import normalize_json_value
from downgrade_tester.core.json_types import JsonValue
from downgrade_tester.core.schemas import PreparedCase

InputFactory = Callable[[random.Random], dict[str, JsonValue]]
Solver = Callable[..., object]


@dataclass(frozen=True, slots=True)
class CaseSpec:
    """描述一个可被评测的 Python case。

    Attributes:
        case_id: case 标识。
        description: case 描述。
        input_factory: 根据 `random.Random(seed)` 生成具体输入的函数。
        solver: 真实执行的 Python 逻辑，运行中通过 `checkpoint` 主动发出轨迹。
    """

    case_id: str
    description: str
    input_factory: InputFactory
    solver: Solver

    def prepare(self, seed: int) -> PreparedCase:
        """根据 seed 生成本次运行的具体输入与源码文本。

        Args:
            seed: 用于生成具体输入的随机种子。

        Returns:
            当前 case 对应的 `PreparedCase`。
        """

        rng = random.Random(seed)
        raw_inputs = self.input_factory(rng)
        normalized_inputs = {
            key: normalize_json_value(value) for key, value in raw_inputs.items()
        }
        source_code = textwrap.dedent(inspect.getsource(self.solver)).strip() + "\n"

        return PreparedCase(
            case_id=self.case_id,
            description=self.description,
            seed=seed,
            inputs=normalized_inputs,
            source_code=source_code,
        )

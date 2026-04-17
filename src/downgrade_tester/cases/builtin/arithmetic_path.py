"""生成长动态执行轨迹的内置 case。"""

from __future__ import annotations

import random

from downgrade_tester.cases.base import CaseSpec
from downgrade_tester.core.json_types import JsonValue


def _build_inputs(rng: random.Random) -> dict[str, JsonValue]:
    """构造当前 case 的具体输入。

    Args:
        rng: 绑定了固定 seed 的随机数生成器。

    Returns:
        供 case 执行使用的 JSON 可序列化输入。
    """

    return {
        "a": rng.randint(3, 19),
        "b": rng.randint(4, 23),
        "c": rng.randint(5, 29),
        "d": rng.randint(2, 17),
    }


def _solve(a: int, b: int, c: int, d: int, checkpoint) -> None:
    """执行带长轨迹的分支循环逻辑。

    这个实现会稳定地产生一百多到三百多条中途轨迹点。
    轨迹长度由输入决定，但所有循环都有明确上界，不会形成死循环。

    Args:
        a: 输入整数。
        b: 输入整数。
        c: 输入整数。
        d: 输入整数。
        checkpoint: 用于发出轨迹事件的回调。
    """

    anchor = ((a * 17) + (b * 11) - (c * 7) + (d * 13)) % 1009
    rows = 8 + ((a * 3 + c + d) % 6)
    cols = 14 + ((b * 5 + c * 2 + a) % 11)
    state = (anchor + a * b + c + d) % 4093
    checkpoint(
        "plan_ready",
        {
            "rows": rows,
            "cols": cols,
            "anchor": anchor,
            "state": state,
        },
    )

    for row in range(rows):
        row_seed = (anchor + row * (a + c + 3) + d * d + b) % 997
        row_acc = (state + row_seed + row + c) % 8191
        checkpoint(
            "row_start",
            {
                "row": row,
                "row_seed": row_seed,
                "row_acc": row_acc,
            },
        )

        for col in range(cols):
            gate = (row_seed + col * col + state + (a * (col + 1)) + row_acc) % 4

            if gate == 0:
                twist = (state * 3 + row_acc + a + col + row) % 10007
                row_acc = (row_acc + twist + c + row) % 8191
                state = (twist + row_seed + d) % 10007
                branch = "mix"
            elif gate == 1:
                twist = (state + row_acc * 2 + b + (col * 3) + row_seed) % 10007
                row_acc = ((row_acc ^ twist) + d + col) % 8191
                state = (twist + a + c + row) % 10007
                branch = "fold"
            elif gate == 2:
                twist = ((state ^ row_acc) + (a * b) + c + row + col) % 10007
                row_acc = (row_acc + twist + b + d) % 8191
                state = (state + twist + row_seed + col) % 10007
                branch = "twist"
            else:
                twist = (state * 2 + row_acc + d + row_seed - col) % 10007
                row_acc = (row_acc + twist + a + b + c) % 8191
                state = (twist + row + col + d) % 10007
                branch = "shift"

            cell_score = (state + row_acc + row_seed + col) % 2048
            checkpoint(
                "cell_done",
                {
                    "r": row,
                    "c": col,
                    "branch": branch,
                    "state": state,
                    "score": cell_score,
                },
            )

        row_digest = ((state * 5) + row_acc + row_seed + row + cols) % 16384
        checkpoint(
            "row_end",
            {
                "row": row,
                "digest": row_digest,
                "state": state,
            },
        )
        state = (state + row_digest + (row % 3) + a + d) % 10007

    total_cells = rows * cols
    tail = (state * 7 + total_cells + anchor + b) % 65521
    checkpoint(
        "final_summary",
        {
            "tail": tail,
            "state": state,
            "total_cells": total_cells,
        },
    )


def build_arithmetic_path_case() -> CaseSpec:
    """构造长轨迹 arithmetic path case。

    Returns:
        一个输入简单但中间轨迹较长的内置 case。
    """

    return CaseSpec(
        case_id="arithmetic_path_v1",
        description=(
            "Simple integer inputs with bounded nested loops and branching state "
            "updates. The concrete execution path emits well over one hundred "
            "checkpoint events and may exceed three hundred events."
        ),
        input_factory=_build_inputs,
        solver=_solve,
    )

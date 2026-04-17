def _solve(a: int, b: int, c: int, checkpoint) -> None:
    """执行带动态分支和循环的示例逻辑。

    Args:
        a: 输入整数。
        b: 输入整数。
        c: 输入整数。
        checkpoint: 用于发出轨迹事件的回调。
    """

    mix = ((a * 3) ^ (b + 5)) - c
    checkpoint("mix_ready", {"mix": mix})

    window = (mix % 7) + (a - b)
    checkpoint("window_ready", {"window": window})

    if window % 2 == 0:
        checkpoint("branch_taken", {"branch": "even"})
        steps = (c % 3) + 1
        value = window + c
        for index in range(steps):
            value = (value * 2) - a + index
            checkpoint("loop_iter_end", {"i": index, "value": value})
    else:
        checkpoint("branch_taken", {"branch": "odd"})
        steps = (abs(window) % 4) + 1
        value = window - c
        for index in range(steps):
            value = (value * 3) + b - index
            checkpoint("loop_iter_end", {"i": index, "value": value})

    tail = (value % 11) + steps + (a % 2)
    checkpoint("tail_ready", {"tail": tail, "steps": steps})

    summary = {"parity": "even" if tail % 2 == 0 else "odd", "final": value}
    checkpoint("summary_ready", summary)

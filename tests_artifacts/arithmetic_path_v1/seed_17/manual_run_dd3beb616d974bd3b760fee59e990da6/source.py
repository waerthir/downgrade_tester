def _solve(a: int, b: int, c: int, checkpoint) -> None:
    """执行一个带分支和可变长度循环的轨迹。

    Args:
        a: 第一个整数输入。
        b: 第二个整数输入。
        c: 第三个整数输入。
        checkpoint: 用于记录 checkpoint 状态的回调。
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

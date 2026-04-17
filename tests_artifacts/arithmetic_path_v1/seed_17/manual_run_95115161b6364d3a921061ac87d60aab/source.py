def _solve(a: int, b: int, c: int, checkpoint) -> None:
    """执行一个带分支的算术路径并产出稳定 checkpoint。

    Args:
        a: 第一个整数输入。
        b: 第二个整数输入。
        c: 第三个整数输入。
        checkpoint: 用于记录 checkpoint 状态的回调。
    """

    mix = ((a * 3) ^ (b + 5)) - c
    checkpoint("cp0", {"mix": mix})

    window = (mix % 7) + (a - b)
    checkpoint("cp1", {"window": window})

    if window % 2 == 0:
        branch = (window // 2) + c
    else:
        branch = (window * 3) - a
    checkpoint("cp2", {"branch": branch})

    bucket = [a + branch, b - window, c ^ (branch & 7)]
    checkpoint("cp3", {"bucket": bucket})

    folded = bucket[0] - bucket[1] + bucket[2]
    checkpoint("cp4", {"folded": folded})

    checksum = (folded % 11) + sum(1 for value in bucket if value % 2 == 0)
    checkpoint("cp5", {"checksum": checksum})

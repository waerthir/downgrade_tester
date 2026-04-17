def _solve(a: int, b: int, c: int, checkpoint) -> None:
    """Run a branchy arithmetic path and emit stable checkpoints.

    Args:
        a: First integer input.
        b: Second integer input.
        c: Third integer input.
        checkpoint: Callback used to record checkpoint states.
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

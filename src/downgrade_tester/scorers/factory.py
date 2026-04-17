"""评分器工厂。"""

from __future__ import annotations

import os

from downgrade_tester.scorers.protocol import Scorer
from downgrade_tester.scorers.sequence import SequenceScorer


def build_scorer(name: str = "sequence") -> Scorer:
    """根据名称构造评分器。

    Args:
        name: 评分器名称。

    Returns:
        构造好的评分器。

    Raises:
        ValueError: 当评分器名称不受支持时抛出。
    """

    if name in {"sequence", "prefix_overall_v1"}:
        return SequenceScorer()
    raise ValueError(f"Unsupported scorer: {name!r}")


def build_scorer_from_env() -> Scorer:
    """根据环境变量构造评分器。

    Returns:
        构造好的评分器。
    """

    return build_scorer(os.getenv("DOWNGRADE_TESTER_SCORER", "sequence"))

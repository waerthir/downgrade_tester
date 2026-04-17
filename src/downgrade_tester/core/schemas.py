"""评测流程中使用的数据结构。"""

from __future__ import annotations

from dataclasses import dataclass

from downgrade_tester.core.json_types import JsonValue


@dataclass(frozen=True, slots=True)
class CheckpointRecord:
    """单个轨迹事件。

    Attributes:
        checkpoint_id: 事件名称。
        value: 事件对应的 JSON 值。
    """

    checkpoint_id: str
    value: JsonValue


@dataclass(frozen=True, slots=True)
class PreparedCase:
    """已经绑定具体输入和源码文本的 case。

    Attributes:
        case_id: case 标识。
        description: case 描述。
        seed: 用于生成本次具体输入的随机种子，只用于内部复现。
        inputs: 本次运行已经生成好的具体输入。
        source_code: 当前 case 的 Python 源码文本。
    """

    case_id: str
    description: str
    seed: int
    inputs: dict[str, JsonValue]
    source_code: str


@dataclass(frozen=True, slots=True)
class TruthResult:
    """真实执行得到的结果。

    Attributes:
        prepared_case: 已经绑定具体输入的 case。
        checkpoints: 真实执行收集到的动态轨迹。
        return_value: solver 的返回值，仅作为调试信息保存。
    """

    prepared_case: PreparedCase
    checkpoints: tuple[CheckpointRecord, ...]
    return_value: object | None


@dataclass(frozen=True, slots=True)
class ModelResult:
    """模型输出解析后的结果。

    Attributes:
        raw_response: 模型原始响应文本。
        checkpoints: 从模型响应中解析出的动态轨迹。
        error: 解析失败时的错误信息。
    """

    raw_response: str
    checkpoints: tuple[CheckpointRecord, ...]
    error: str | None = None


@dataclass(frozen=True, slots=True)
class ScoreResult:
    """单个评分器的输出。

    Attributes:
        scorer_id: 评分器标识。
        metrics: 评分器暴露的数值指标。
        details: 评分器附带的调试信息。
    """

    scorer_id: str
    metrics: dict[str, float]
    details: dict[str, JsonValue]

    @property
    def overall_ratio(self) -> float | None:
        """读取 `overall_ratio` 指标。

        Returns:
            若评分器产出了该指标则返回其数值，否则返回 `None`。
        """

        return self.metrics.get("overall_ratio")

    @property
    def prefix_ratio(self) -> float | None:
        """读取 `prefix_ratio` 指标。

        Returns:
            若评分器产出了该指标则返回其数值，否则返回 `None`。
        """

        return self.metrics.get("prefix_ratio")

    @property
    def step_matches(self) -> tuple[bool, ...]:
        """读取逐位置比较后的布尔序列。

        Returns:
            若 `details["step_matches"]` 存在且为列表，则转成布尔元组返回。
            否则返回空元组。
        """

        raw_value = self.details.get("step_matches")
        if not isinstance(raw_value, list):
            return ()
        return tuple(bool(item) for item in raw_value)


@dataclass(frozen=True, slots=True)
class EvaluationResult:
    """一次单次运行的评测结果。

    Attributes:
        truth_result: 真值执行结果。
        model_result: 模型输出解析结果。
        score: 当前唯一评分器的评分结果。
    """

    truth_result: TruthResult
    model_result: ModelResult
    score: ScoreResult

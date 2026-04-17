"""模型请求与 prompt 构造。"""

from __future__ import annotations

import json
from dataclasses import dataclass

from downgrade_tester.core.schemas import PreparedCase

DEFAULT_SYSTEM_PROMPT = (
    "You simulate deterministic Python execution. "
    "Given a function and concrete inputs, output only the execution trace "
    "as strict JSON. Do not add explanations."
)


@dataclass(frozen=True, slots=True)
class ModelRequest:
    """发给模型的请求对象。

    Attributes:
        case_id: 当前 case 标识。
        seed: 本次运行使用的 seed，只用于内部复现与 mock 查找。
        system_prompt: 发给模型的 system prompt。
        user_prompt: 发给模型的 user prompt。
    """

    case_id: str
    seed: int
    system_prompt: str
    user_prompt: str


class PromptBuilder:
    """根据 `PreparedCase` 构造模型请求。"""

    def __init__(self, system_prompt: str = DEFAULT_SYSTEM_PROMPT) -> None:
        """初始化 prompt 构造器。

        Args:
            system_prompt: 默认使用的 system prompt。
        """

        self._system_prompt = system_prompt

    def build(self, prepared_case: PreparedCase) -> ModelRequest:
        """根据已准备好的 case 构造请求。

        Args:
            prepared_case: 已经绑定具体输入的 case。

        Returns:
            发给模型的请求对象。
        """

        inputs_json = json.dumps(
            prepared_case.inputs, ensure_ascii=False, indent=2, sort_keys=True
        )
        user_prompt = f"""Case ID: {prepared_case.case_id}
Description: {prepared_case.description}

Python source:
```python
{prepared_case.source_code}```

Concrete inputs:
```json
{inputs_json}
```

Return only strict JSON in this schema:
```json
{{
  "checkpoints": [
    {{"id": "event_name", "value": <json_value>}}
  ]
}}
```

Emit as many checkpoint items as this concrete execution path actually produces."""

        return ModelRequest(
            case_id=prepared_case.case_id,
            seed=prepared_case.seed,
            system_prompt=self._system_prompt,
            user_prompt=user_prompt,
        )

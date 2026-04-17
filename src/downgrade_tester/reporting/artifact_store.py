"""评测产物落盘。"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from downgrade_tester.core.prompt_builder import ModelRequest
from downgrade_tester.core.schemas import EvaluationResult


class ArtifactStore:
    """负责把请求、响应和评测结果写入磁盘。"""

    def __init__(self, root_dir: str | Path = "artifacts") -> None:
        """初始化落盘目录。

        Args:
            root_dir: 产物根目录。
        """

        self._root_dir = Path(root_dir)

    def save(
        self,
        request: ModelRequest,
        evaluation_result: EvaluationResult,
        run_id: str | None = None,
    ) -> Path:
        """把单次运行的全部产物写盘。

        Args:
            request: 当前运行的模型请求。
            evaluation_result: 当前运行的评测结果。
            run_id: 可选的运行 ID；若不提供则自动生成。

        Returns:
            本次运行对应的目录路径。
        """

        prepared_case = evaluation_result.truth_result.prepared_case
        resolved_run_id = run_id or self._build_run_id()
        run_dir = (
            self._root_dir
            / prepared_case.case_id
            / f"seed_{prepared_case.seed}"
            / resolved_run_id
        )
        run_dir.mkdir(parents=True, exist_ok=False)

        self._write_json(run_dir / "request.json", asdict(request))
        self._write_json(run_dir / "evaluation.json", asdict(evaluation_result))
        (run_dir / "source.py").write_text(prepared_case.source_code, encoding="utf-8")
        (run_dir / "raw_response.txt").write_text(
            evaluation_result.model_result.raw_response,
            encoding="utf-8",
        )
        return run_dir

    def _build_run_id(self) -> str:
        """生成默认运行 ID。"""

        timestamp = datetime.now(timezone.utc)
        return timestamp.strftime("run_%Y%m%dT%H%M%S%fZ")

    def _write_json(self, path: Path, payload: object) -> None:
        """将对象以 JSON 形式写入磁盘。"""

        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

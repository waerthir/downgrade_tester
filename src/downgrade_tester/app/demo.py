"""单次运行主路径的 demo。"""

from __future__ import annotations

import json
import pathlib
import sys
from dataclasses import asdict

if __package__ in (None, ""):
    SRC_ROOT = pathlib.Path(__file__).resolve().parents[2]
    if str(SRC_ROOT) not in sys.path:
        sys.path.insert(0, str(SRC_ROOT))
    from downgrade_tester.app.bootstrap import build_demo_context
else:
    from .bootstrap import build_demo_context


def main() -> None:
    """运行一次完整的单次评测。"""

    context = build_demo_context()
    task = context.task
    executor = context.executor
    request = executor.build_request(task)
    raw_response = executor.model.complete(request)
    evaluation = executor.evaluate_response(task, raw_response)
    run_dir = context.artifact_store.save(request, evaluation)

    print("=== System Prompt ===")
    print(request.system_prompt)
    print()
    print("=== User Prompt ===")
    print(request.user_prompt)
    print()
    print("=== Evaluation Result ===")
    print(json.dumps(asdict(evaluation), ensure_ascii=False, indent=2))
    print()
    print("=== Artifacts ===")
    print(run_dir)


if __name__ == "__main__":
    main()

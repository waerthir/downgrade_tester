"""单次运行执行器相关的单元测试。"""

from __future__ import annotations

import json
import os
import pathlib
import requests
import sys
import unittest
import uuid

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from downgrade_tester.cases import build_arithmetic_path_case  # noqa: E402
from downgrade_tester.app.bootstrap import build_demo_context  # noqa: E402
from downgrade_tester.core.executor import SingleRunExecutor  # noqa: E402
from downgrade_tester.core.prompt_builder import ModelRequest  # noqa: E402
from downgrade_tester.core.task import SingleRunTask  # noqa: E402
from downgrade_tester.env import load_dotenv  # noqa: E402
from downgrade_tester.models.factory import build_model_adapter  # noqa: E402
from downgrade_tester.models.client import OpenAICompatibleClient  # noqa: E402
from downgrade_tester.models.openai_compatible import (  # noqa: E402
    MockModelAdapter,
    OpenAICompatibleAdapter,
    StaticResponseAdapter,
)
from downgrade_tester.reporting.artifact_store import ArtifactStore  # noqa: E402
from downgrade_tester.scorers.sequence import SequenceScorer  # noqa: E402


class _FakeOpenAICompatibleClient:
    """用于测试真实适配器提取逻辑的假客户端。"""

    def __init__(self, payload: dict[str, object] | None) -> None:
        """初始化假客户端。

        Args:
            payload: 每次调用时返回的固定响应体。
        """

        self.payload = payload
        self.calls: list[tuple[str, str]] = []

    def chat_json(self, system_prompt: str, user_prompt: str) -> dict[str, object] | None:
        """记录调用参数并返回预置响应。

        Args:
            system_prompt: system prompt。
            user_prompt: user prompt。

        Returns:
            预置响应体。
        """

        self.calls.append((system_prompt, user_prompt))
        return self.payload


class _FakeStreamingResponse:
    """用于测试 SSE 解析的假响应对象。"""

    def __init__(
        self,
        lines: list[str],
        *,
        content_type: str = "text/event-stream",
    ) -> None:
        """初始化假响应。

        Args:
            lines: `iter_lines()` 应返回的文本行。
            content_type: 响应头中的 `Content-Type`。
        """

        self._lines = lines
        self.headers = {"Content-Type": content_type}

    def iter_lines(self, decode_unicode: bool = False) -> list[str]:
        """返回预设的流式行序列。"""

        del decode_unicode
        return self._lines


class SingleRunExecutorTest(unittest.TestCase):
    """测试单次运行主路径。"""

    def test_run_scores_prefix_and_overall_ratio(self) -> None:
        """测试单个中间步骤出错时的评分结果。"""

        task = SingleRunTask(case=build_arithmetic_path_case(), seed=17)
        seedless_executor = SingleRunExecutor(model=StaticResponseAdapter(raw_response="{}"))
        truth_result = seedless_executor.truth_runner.run(task)
        trace = [
            {"id": checkpoint.checkpoint_id, "value": checkpoint.value}
            for checkpoint in truth_result.checkpoints
        ]
        trace[2] = {"id": trace[2]["id"], "value": {"branch": -1}}

        executor = SingleRunExecutor(
            model=StaticResponseAdapter(
                raw_response=json.dumps({"checkpoints": trace}, ensure_ascii=False),
            ),
            scorer=SequenceScorer(),
        )
        evaluation = executor.run(task)
        expected_matches = tuple(index != 2 for index in range(len(trace)))

        self.assertEqual(evaluation.score.step_matches, expected_matches)
        self.assertEqual(evaluation.score.prefix_ratio, 2 / len(trace))
        self.assertEqual(
            evaluation.score.overall_ratio,
            (len(trace) - 1) / len(trace),
        )

    def test_evaluate_response_invalid_json_scores_zero(self) -> None:
        """测试非法 JSON 响应会得到全错的轨迹比较结果。"""

        task = SingleRunTask(case=build_arithmetic_path_case(), seed=17)
        executor = SingleRunExecutor(model=StaticResponseAdapter(raw_response="unused"))
        truth_result = executor.truth_runner.run(task)

        evaluation = executor.evaluate_response(task, "not json at all")

        self.assertIsNotNone(evaluation.model_result.error)
        self.assertEqual(
            evaluation.score.step_matches,
            tuple(False for _ in truth_result.checkpoints),
        )
        self.assertEqual(evaluation.score.prefix_ratio, 0.0)
        self.assertEqual(evaluation.score.overall_ratio, 0.0)

    def test_run_uses_bound_mock_model(self) -> None:
        """测试执行器会使用自身绑定的模型入口完成一次运行。"""

        task = SingleRunTask(case=build_arithmetic_path_case(), seed=17)
        truth_executor = SingleRunExecutor(model=StaticResponseAdapter(raw_response="{}"))
        truth_result = truth_executor.truth_runner.run(task)

        adapter = MockModelAdapter()
        adapter.register_truth(truth_result)
        executor = SingleRunExecutor(model=adapter)

        evaluation = executor.run(task)

        self.assertIsNone(evaluation.model_result.error)
        self.assertEqual(
            evaluation.score.step_matches,
            tuple(True for _ in truth_result.checkpoints),
        )
        self.assertEqual(evaluation.score.prefix_ratio, 1.0)
        self.assertEqual(evaluation.score.overall_ratio, 1.0)

    def test_prompt_uses_concrete_inputs_without_seed_metadata(self) -> None:
        """测试 prompt 只包含具体输入，不包含 seed 或固定长度提示。"""

        task = SingleRunTask(case=build_arithmetic_path_case(), seed=17)
        executor = SingleRunExecutor(model=StaticResponseAdapter(raw_response="{}"))

        request = executor.build_request(task)

        self.assertNotIn("Seed:", request.user_prompt)
        self.assertNotIn("Expected checkpoint order:", request.user_prompt)
        self.assertIn("Concrete inputs:", request.user_prompt)
        self.assertIn(
            "Emit as many checkpoint items as this concrete execution path actually produces.",
            request.user_prompt,
        )

    def test_truth_trace_length_changes_with_different_seeds(self) -> None:
        """测试同一个 case 在不同 seed 下会得到不同长度的真实轨迹。"""

        executor = SingleRunExecutor(model=StaticResponseAdapter(raw_response="{}"))
        task_short = SingleRunTask(case=build_arithmetic_path_case(), seed=1)
        task_long = SingleRunTask(case=build_arithmetic_path_case(), seed=2)

        truth_result_short = executor.truth_runner.run(task_short)
        truth_result_long = executor.truth_runner.run(task_long)

        self.assertNotEqual(
            len(truth_result_short.checkpoints),
            len(truth_result_long.checkpoints),
        )

    def test_artifact_store_writes_expected_files(self) -> None:
        """测试落盘模块会写出请求、源码和评测结果。"""

        task = SingleRunTask(case=build_arithmetic_path_case(), seed=17)
        truth_executor = SingleRunExecutor(model=StaticResponseAdapter(raw_response="{}"))
        truth_result = truth_executor.truth_runner.run(task)

        adapter = MockModelAdapter()
        adapter.register_truth(
            truth_result,
            corrupt_at_index=2,
            corrupt_value={"branch": -1},
        )
        executor = SingleRunExecutor(model=adapter)

        request = executor.build_request(task)
        evaluation = executor.run(task)

        store = ArtifactStore(PROJECT_ROOT / "tests_artifacts")
        run_dir = store.save(
            request,
            evaluation,
            run_id=f"manual_run_{uuid.uuid4().hex}",
        )

        self.assertTrue((run_dir / "request.json").exists())
        self.assertTrue((run_dir / "evaluation.json").exists())
        self.assertTrue((run_dir / "source.py").exists())
        self.assertTrue((run_dir / "raw_response.txt").exists())

        payload = json.loads((run_dir / "evaluation.json").read_text(encoding="utf-8"))
        score = payload["score"]
        self.assertEqual(score["scorer_id"], "prefix_overall_v1")
        self.assertAlmostEqual(
            score["metrics"]["prefix_ratio"],
            2 / len(truth_result.checkpoints),
        )
        self.assertAlmostEqual(
            score["metrics"]["overall_ratio"],
            (len(truth_result.checkpoints) - 1) / len(truth_result.checkpoints),
        )

    def test_openai_compatible_adapter_extracts_chat_completion_text(self) -> None:
        """测试适配器可以提取 chat completions 的内容文本。"""

        request = ModelRequest(
            case_id="demo_case",
            seed=1,
            system_prompt="system",
            user_prompt="user",
        )
        fake_client = _FakeOpenAICompatibleClient(
            {
                "choices": [
                    {
                        "message": {
                            "content": '{"checkpoints": [{"id": "cp0", "value": {"x": 1}}]}'
                        }
                    }
                ]
            }
        )
        adapter = OpenAICompatibleAdapter(client=fake_client)  # type: ignore[arg-type]

        raw_response = adapter.complete(request)

        self.assertEqual(
            raw_response,
            '{"checkpoints": [{"id": "cp0", "value": {"x": 1}}]}',
        )
        self.assertEqual(fake_client.calls, [("system", "user")])

    def test_openai_compatible_adapter_extracts_responses_output_text(self) -> None:
        """测试适配器可以提取 responses 接口的 output_text。"""

        request = ModelRequest(
            case_id="demo_case",
            seed=1,
            system_prompt="system",
            user_prompt="user",
        )
        fake_client = _FakeOpenAICompatibleClient(
            {
                "output_text": '{"checkpoints": [{"id": "cp0", "value": {"x": 2}}]}',
            }
        )
        adapter = OpenAICompatibleAdapter(client=fake_client)  # type: ignore[arg-type]

        raw_response = adapter.complete(request)

        self.assertEqual(
            raw_response,
            '{"checkpoints": [{"id": "cp0", "value": {"x": 2}}]}',
        )

    def test_openai_compatible_client_builds_responses_payload(self) -> None:
        """测试客户端能构造 responses 接口的请求体。"""

        client = OpenAICompatibleClient(
            base_url="https://example.com/openai",
            api_key="test-key",
            model="gpt-5.4",
            api_mode="responses",
            timeout_seconds=180,
            temperature=0.0,
            reasoning_effort="high",
        )

        payload = client._build_responses_payload("system", "user")

        self.assertEqual(payload["model"], "gpt-5.4")
        self.assertEqual(payload["reasoning"], {"effort": "high"})
        self.assertTrue(payload["stream"])
        self.assertEqual(payload["input"][0]["content"][0]["text"], "system")
        self.assertEqual(payload["input"][1]["content"][0]["text"], "user")

    def test_openai_compatible_client_reads_responses_sse_stream(self) -> None:
        """测试客户端能从 responses 的 SSE 流中拼回最终文本。"""

        client = OpenAICompatibleClient(
            base_url="https://example.com/openai",
            api_key="test-key",
            model="gpt-5.4",
            api_mode="responses",
        )
        stream_response = _FakeStreamingResponse(
            [
                "event: response.output_text.delta",
                'data: {"type":"response.output_text.delta","delta":"{\\"checkpoints\\":"}',
                "",
                "event: response.output_text.delta",
                'data: {"type":"response.output_text.delta","delta":" []}"}',
                "",
                "event: response.completed",
                'data: {"type":"response.completed","response":{"id":"resp_123"}}',
                "",
                "data: [DONE]",
                "",
            ]
        )

        payload = client._read_responses_stream(stream_response)  # type: ignore[arg-type]

        self.assertEqual(payload["id"], "resp_123")
        self.assertEqual(payload["output_text"], '{"checkpoints": []}')

    def test_openai_compatible_client_http_error_contains_response_body(self) -> None:
        """测试 HTTP 错误会附带状态码、URL 和响应正文。"""

        client = OpenAICompatibleClient(
            base_url="https://example.com/openai",
            api_key="test-key",
            model="gpt-5.4",
        )
        response = requests.Response()
        response.status_code = 400
        response.url = "https://example.com/openai/responses"
        response.reason = "Bad Request"
        response._content = b'{"error":"bad payload"}'

        prepared_request = requests.PreparedRequest()
        prepared_request.prepare(method="POST", url=response.url)
        response.request = prepared_request

        with self.assertRaises(requests.HTTPError) as context:
            client._raise_for_status_with_details(response)

        message = str(context.exception)
        self.assertIn("HTTP 400", message)
        self.assertIn(response.url, message)
        self.assertIn('{"error":"bad payload"}', message)

    def test_model_factory_builds_openai_compatible_adapter(self) -> None:
        """测试模型工厂能构造 OpenAI 兼容适配器。"""

        adapter = build_model_adapter(
            provider="openai_compatible",
            base_url="https://example.com/openai",
            api_key="test-key",
            model="gpt-5.4",
            api_mode="responses",
            timeout_seconds=180,
            temperature=0.0,
            reasoning_effort="high",
        )

        self.assertIsInstance(adapter, OpenAICompatibleAdapter)
        self.assertEqual(adapter.client.base_url, "https://example.com/openai")
        self.assertEqual(adapter.client.model, "gpt-5.4")

    def test_bootstrap_builds_demo_context(self) -> None:
        """测试 bootstrap 会装配 demo 需要的任务与执行器。"""

        context = build_demo_context(seed=17)

        self.assertEqual(context.task.seed, 17)
        self.assertEqual(context.task.case.case_id, "arithmetic_path_v1")
        self.assertIsInstance(context.executor.model, OpenAICompatibleAdapter)
        self.assertEqual(context.executor.scorer.scorer_id, "prefix_overall_v1")

    def test_load_dotenv_reads_key_value_pairs(self) -> None:
        """验证 `.env` 加载器会把键值对写入环境变量。"""

        dotenv_path = PROJECT_ROOT / "tests_artifacts" / f"dotenv_{uuid.uuid4().hex}.env"
        dotenv_path.parent.mkdir(parents=True, exist_ok=True)
        dotenv_path.write_text(
            "\n".join(
                [
                    "TEST_DOTENV_ALPHA=alpha",
                    'TEST_DOTENV_BRAVO="bravo value"',
                ]
            ),
            encoding="utf-8",
        )

        original_alpha = os.environ.pop("TEST_DOTENV_ALPHA", None)
        original_bravo = os.environ.pop("TEST_DOTENV_BRAVO", None)
        try:
            loaded_path = load_dotenv(dotenv_path)

            self.assertEqual(loaded_path, dotenv_path)
            self.assertEqual(os.environ["TEST_DOTENV_ALPHA"], "alpha")
            self.assertEqual(os.environ["TEST_DOTENV_BRAVO"], "bravo value")
        finally:
            if original_alpha is None:
                os.environ.pop("TEST_DOTENV_ALPHA", None)
            else:
                os.environ["TEST_DOTENV_ALPHA"] = original_alpha

            if original_bravo is None:
                os.environ.pop("TEST_DOTENV_BRAVO", None)
            else:
                os.environ["TEST_DOTENV_BRAVO"] = original_bravo

            if dotenv_path.exists():
                dotenv_path.unlink()


if __name__ == "__main__":
    unittest.main()

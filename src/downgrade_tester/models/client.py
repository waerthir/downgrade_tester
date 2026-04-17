"""OpenAI 兼容接口的 HTTP 客户端。"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

import requests


class OpenAICompatibleClient:
    """用于调用 OpenAI 兼容接口的 HTTP 客户端。"""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        api_mode: str = "responses",
        timeout_seconds: int = 120,
        temperature: float = 0.0,
        reasoning_effort: str = "medium",
    ) -> None:
        """初始化客户端配置。

        Args:
            base_url: 接口基础地址。
            api_key: API key。
            model: 目标模型名。
            api_mode: 接口模式，支持 `responses` 和 `chat`。
            timeout_seconds: 请求超时时间，单位为秒。
            temperature: `chat/completions` 模式下使用的温度参数。
            reasoning_effort: 推理强度配置。
        """

        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.api_mode = api_mode
        self.timeout_seconds = timeout_seconds
        self.temperature = temperature
        self.reasoning_effort = reasoning_effort

    def _headers(self, accept: str) -> Dict[str, str]:
        """构造请求头。

        Args:
            accept: `Accept` 头字段。

        Returns:
            HTTP 请求头字典。
        """

        return {
            "Content-Type": "application/json",
            "Accept": accept,
            "Authorization": f"Bearer {self.api_key}",
            "Connection": "close",
        }

    def _build_chat_payload(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """构造 `chat/completions` 请求体。

        Args:
            system_prompt: system prompt。
            user_prompt: user prompt。

        Returns:
            `chat/completions` 请求体。
        """

        return {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "response_format": {"type": "json_object"},
            "reasoning_effort": self.reasoning_effort,
            "stream": False,
        }

    def _build_responses_payload(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> Dict[str, Any]:
        """构造 `responses` 请求体。

        Args:
            system_prompt: system prompt。
            user_prompt: user prompt。

        Returns:
            `responses` 请求体。
        """

        return {
            "model": self.model,
            "input": [
                {
                    "role": "system",
                    "content": [{"type": "input_text", "text": system_prompt}],
                },
                {
                    "role": "user",
                    "content": [{"type": "input_text", "text": user_prompt}],
                },
            ],
            "reasoning": {"effort": self.reasoning_effort},
            "stream": True,
        }

    def _post_chat(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """调用 `chat/completions` 接口。

        Args:
            payload: 请求体。

        Returns:
            解析后的 JSON 响应。
        """

        url = self.base_url + "/chat/completions"
        response = requests.post(
            url,
            headers=self._headers("application/json"),
            json=payload,
            timeout=self.timeout_seconds,
        )
        self._raise_for_status_with_details(response)
        return response.json()

    def _post_responses(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """调用 `responses` 接口。

        Args:
            payload: 请求体。

        Returns:
            从 SSE 流重建出的最终响应 JSON。
        """

        url = self.base_url + "/responses"
        response = requests.post(
            url,
            headers=self._headers("text/event-stream"),
            json=payload,
            timeout=self.timeout_seconds,
            stream=True,
        )
        try:
            self._raise_for_status_with_details(response)
            if not self._is_sse_response(response):
                return response.json()
            return self._read_responses_stream(response)
        finally:
            response.close()

    def _raise_for_status_with_details(self, response: requests.Response) -> None:
        """检查 HTTP 状态码并在失败时附带响应正文。

        Args:
            response: `requests` 返回的响应对象。

        Raises:
            requests.HTTPError: 当响应状态码是错误状态时抛出，异常消息会包含
                状态码、URL 和响应正文。
        """

        try:
            response.raise_for_status()
        except requests.HTTPError as exc:
            method = "UNKNOWN" if response.request is None else response.request.method
            body = self._format_error_body(response)
            message = (
                f"HTTP {response.status_code} returned from {method} {response.url}. "
                f"Response body: {body}"
            )
            raise requests.HTTPError(
                message,
                request=response.request,
                response=response,
            ) from exc

    def _format_error_body(self, response: requests.Response) -> str:
        """格式化 HTTP 错误响应正文。

        Args:
            response: `requests` 返回的响应对象。

        Returns:
            适合写入异常消息的响应正文。
        """

        body = response.text.strip()
        if not body:
            return "<empty response body>"

        max_length = 4000
        if len(body) <= max_length:
            return body

        return body[:max_length] + "...<truncated>"

    def _is_sse_response(self, response: requests.Response) -> bool:
        """判断响应是否为 SSE 流。

        Args:
            response: `requests` 返回的响应对象。

        Returns:
            若响应头表明这是 SSE 流，则返回 `True`。
        """

        content_type = response.headers.get("Content-Type", "")
        return "text/event-stream" in content_type.lower()

    def _read_responses_stream(self, response: requests.Response) -> Dict[str, Any]:
        """读取 `responses` SSE 流并还原最终响应。

        Args:
            response: 流式 HTTP 响应对象。

        Returns:
            从流式事件重建出的响应 JSON。
        """

        output_text_parts: list[str] = []
        final_payload: Dict[str, Any] | None = None

        for event_name, data_text in self._iter_sse_messages(response):
            if data_text == "[DONE]":
                break

            try:
                payload = json.loads(data_text)
            except json.JSONDecodeError:
                continue

            completed_payload = self._consume_responses_event(
                event_name=event_name,
                payload=payload,
                output_text_parts=output_text_parts,
            )
            if completed_payload is not None:
                final_payload = completed_payload

        if final_payload is None:
            return {"output_text": "".join(output_text_parts)}

        if output_text_parts and not self._payload_has_output_text(final_payload):
            final_payload = dict(final_payload)
            final_payload["output_text"] = "".join(output_text_parts)
        return final_payload

    def _iter_sse_messages(self, response: requests.Response) -> list[tuple[str, str]]:
        """按 SSE 语义切分事件消息。

        Args:
            response: 流式 HTTP 响应对象。

        Returns:
            事件名和数据正文的列表。
        """

        messages: list[tuple[str, str]] = []
        current_event = ""
        data_lines: list[str] = []

        for raw_line in response.iter_lines(decode_unicode=True):
            if raw_line is None:
                continue

            line = raw_line.rstrip("\r")
            if not line:
                if data_lines:
                    messages.append((current_event, "\n".join(data_lines)))
                current_event = ""
                data_lines = []
                continue

            if line.startswith(":"):
                continue

            if line.startswith("event:"):
                current_event = line[len("event:") :].strip()
                continue

            if line.startswith("data:"):
                data_lines.append(line[len("data:") :].lstrip())

        if data_lines:
            messages.append((current_event, "\n".join(data_lines)))

        return messages

    def _consume_responses_event(
        self,
        *,
        event_name: str,
        payload: Any,
        output_text_parts: list[str],
    ) -> Dict[str, Any] | None:
        """消费单个 `responses` SSE 事件。

        Args:
            event_name: SSE 事件名。
            payload: 解析后的事件 JSON。
            output_text_parts: 已累计的文本片段列表。

        Returns:
            若当前事件携带了完整响应对象，则返回该对象；否则返回 `None`。
        """

        if not isinstance(payload, dict):
            return None

        event_type = event_name or str(payload.get("type", ""))

        if event_type == "response.output_text.delta":
            delta = payload.get("delta")
            if isinstance(delta, str):
                output_text_parts.append(delta)
            return None

        if event_type == "response.output_text.done":
            text = payload.get("text")
            if isinstance(text, str):
                output_text_parts.clear()
                output_text_parts.append(text)
            return None

        if event_type == "response.completed":
            completed_response = payload.get("response")
            if isinstance(completed_response, dict):
                return completed_response
            return payload

        output_text = payload.get("output_text")
        if isinstance(output_text, str) and output_text:
            output_text_parts.clear()
            output_text_parts.append(output_text)

        return None

    def _payload_has_output_text(self, payload: Dict[str, Any]) -> bool:
        """判断最终响应对象是否已包含可直接读取的文本。

        Args:
            payload: 最终响应对象。

        Returns:
            若对象里已有非空 `output_text`，则返回 `True`。
        """

        output_text = payload.get("output_text")
        return isinstance(output_text, str) and bool(output_text.strip())

    def chat_json(self, system_prompt: str, user_prompt: str) -> Optional[Dict[str, Any]]:
        """发送一次请求并返回 JSON 响应体。

        Args:
            system_prompt: system prompt。
            user_prompt: user prompt。

        Returns:
            响应 JSON。若没有设置 API key，则返回 `None`。
        """

        if not self.api_key:
            return None

        if self.api_mode == "responses":
            payload = self._build_responses_payload(system_prompt, user_prompt)
            return self._post_responses(payload)

        return self._post_chat(self._build_chat_payload(system_prompt, user_prompt))

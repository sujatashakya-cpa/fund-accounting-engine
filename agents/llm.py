"""Sequential tool turns shared by the offline script and both hosted providers."""

import json
import os
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Protocol

import httpx

from api.tools import to_anthropic, to_openai


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict
    text: str = ""


Turn = ToolCall | str
ScriptStep = Turn | Callable[[list[dict]], Turn]


class Provider(Protocol):
    def complete(
        self, system: str, instruction: str, tools: list[dict], steps: list[dict]
    ) -> Turn: ...


class ProviderError(RuntimeError):
    """Safe to report in a transcript. Do not include headers or response bodies."""


class FakeProvider:
    """Each step is a tool request, a reply, or a function of completed steps."""

    def __init__(self, script: Iterable[ScriptStep] = ()):
        self.script = iter(script)

    def complete(self, system, instruction, tools, steps):
        try:
            step = next(self.script)
        except StopIteration:
            raise ProviderError("Script ended before a final reply.") from None
        return step(steps) if callable(step) else step


def _post(url, headers, **payload):
    try:
        response = httpx.post(url, headers=headers, json=payload, timeout=90)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as exc:
        raise ProviderError(f"Provider returned HTTP {exc.response.status_code}.") from None
    except (httpx.HTTPError, ValueError):
        raise ProviderError("Unable to read the provider response.") from None


def _key(variable):
    if key := os.getenv(variable):
        return key
    raise ProviderError(f"Set {variable} to use this provider.")


class OpenAIProvider:
    def __init__(self):
        self.input_tokens = 0
        self.output_tokens = 0

    def complete(self, system, instruction, tools, steps):
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": instruction},
        ]
        for i, step in enumerate(steps):
            call_id = f"call_{i}"
            function = {"name": step["tool"], "arguments": json.dumps(step["arguments"])}
            messages.append(
                {
                    "role": "assistant",
                    "content": step.get("text"),
                    "tool_calls": [{"type": "function", "id": call_id, "function": function}],
                }
            )
            messages.append(
                {"role": "tool", "tool_call_id": call_id, "content": json.dumps(step["result"])}
            )
        payload = {"tools": to_openai(tools), "parallel_tool_calls": False} if tools else {}
        data = _post(
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {_key('OPENAI_API_KEY')}"},
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            messages=messages,
            **payload,
        )
        try:
            usage = data.get("usage") or {}
            self.input_tokens += usage.get("prompt_tokens", 0)
            self.output_tokens += usage.get("completion_tokens", 0)
            choice = data["choices"][0]
            message = choice["message"]
            if choice["finish_reason"] == "tool_calls":
                (call,) = message["tool_calls"]
                tool = call["function"]
                return ToolCall(
                    tool["name"], json.loads(tool["arguments"]), message.get("content") or ""
                )
            if choice["finish_reason"] == "stop" and message.get("content"):
                return message["content"]
        except (AttributeError, KeyError, TypeError, IndexError, ValueError):
            pass
        raise ProviderError("Expected one complete OpenAI tool call or reply.")


class AnthropicProvider:
    def complete(self, system, instruction, tools, steps):
        messages = [{"role": "user", "content": instruction}]
        for i, step in enumerate(steps):
            call_id = f"toolu_{i}"
            content = [{"type": "text", "text": step["text"]}] if step.get("text") else []
            content.append(
                {
                    "type": "tool_use",
                    "id": call_id,
                    "name": step["tool"],
                    "input": step["arguments"],
                }
            )
            messages.append({"role": "assistant", "content": content})
            result = {
                "type": "tool_result",
                "tool_use_id": call_id,
                "content": json.dumps(step["result"]),
                "is_error": "error" in step["result"],
            }
            messages.append({"role": "user", "content": [result]})
        payload = {}
        if tools:
            payload["tools"] = to_anthropic(tools)
            payload["tool_choice"] = {"type": "auto", "disable_parallel_tool_use": True}
        data = _post(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": _key("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01"},
            model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6"),
            max_tokens=8192,
            system=system,
            messages=messages,
            **payload,
        )
        try:
            blocks = data["content"]
            text = "".join(b["text"] for b in blocks if b["type"] == "text")
            if data["stop_reason"] == "tool_use":
                (tool,) = [b for b in blocks if b["type"] == "tool_use"]
                return ToolCall(tool["name"], tool["input"], text)
            if data["stop_reason"] == "end_turn" and text:
                return text
        except (KeyError, TypeError, ValueError):
            pass
        raise ProviderError("Expected one complete Anthropic tool call or reply.")


def get_provider(script: Iterable[ScriptStep] = ()) -> Provider:
    match os.getenv("LLM_PROVIDER", "fake").strip().lower():
        case "fake":
            return FakeProvider(script)
        case "openai":
            return OpenAIProvider()
        case "anthropic":
            return AnthropicProvider()
        case _:
            raise ValueError("LLM_PROVIDER must be fake, openai or anthropic.")

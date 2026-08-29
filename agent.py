"""A minimal, dependency-free agent implementation.

The agent keeps a conversation history, asks a "model" (any callable that maps
the history to a response) what to do next, and executes registered tools until
the model returns a final answer.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional

TOOL_CALL_PATTERN = re.compile(r"TOOL:\s*(\w+)\s*(\{.*\})\s*$", re.DOTALL)


@dataclass
class Tool:
    """A capability the agent can invoke."""

    name: str
    description: str
    func: Callable[..., object]

    def run(self, **kwargs: object) -> str:
        return str(self.func(**kwargs))


@dataclass
class Message:
    role: str
    content: str


class Agent:
    """A simple loop: think -> (optionally call a tool) -> observe -> repeat.

    ``model`` is a callable receiving the list of messages and returning the
    next assistant message. A message containing ``TOOL: <name> {json args}``
    triggers a tool call; anything else is treated as the final answer.
    """

    def __init__(
        self,
        model: Callable[[List[Message]], str],
        tools: Optional[List[Tool]] = None,
        system_prompt: str = "You are a helpful agent.",
        max_steps: int = 10,
    ) -> None:
        if max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        self.model = model
        self.tools: Dict[str, Tool] = {tool.name: tool for tool in tools or []}
        self.system_prompt = system_prompt
        self.max_steps = max_steps

    def register_tool(self, tool: Tool) -> None:
        self.tools[tool.name] = tool

    def _initial_messages(self, task: str) -> List[Message]:
        lines = [self.system_prompt]
        if self.tools:
            lines.append("Available tools:")
            lines.extend(
                f"- {tool.name}: {tool.description}" for tool in self.tools.values()
            )
            lines.append(
                'To use a tool reply with: TOOL: <name> {"arg": "value"}. '
                "Otherwise reply with the final answer."
            )
        return [Message("system", "\n".join(lines)), Message("user", task)]

    def run(self, task: str) -> str:
        messages = self._initial_messages(task)

        for _ in range(self.max_steps):
            reply = self.model(messages)
            messages.append(Message("assistant", reply))

            match = TOOL_CALL_PATTERN.search(reply.strip())
            if match is None:
                return reply

            observation = self._call_tool(match.group(1), match.group(2))
            messages.append(Message("user", f"OBSERVATION: {observation}"))

        return "Stopped: reached the maximum number of steps."

    def _call_tool(self, name: str, raw_args: str) -> str:
        tool = self.tools.get(name)
        if tool is None:
            return f"Error: unknown tool {name!r}."
        try:
            args = json.loads(raw_args)
        except json.JSONDecodeError as exc:
            return f"Error: invalid JSON arguments ({exc})."
        if not isinstance(args, dict):
            return "Error: tool arguments must be a JSON object."
        try:
            return tool.run(**args)
        except Exception as exc:  # surface tool failures back to the model
            return f"Error: tool {name!r} failed ({exc})."


def echo_tool() -> Tool:
    """A trivial example tool."""

    return Tool(
        name="echo",
        description="Echoes back the given text. Args: {\"text\": str}",
        func=lambda text: text,
    )


if __name__ == "__main__":  # pragma: no cover - tiny demo
    scripted = iter(
        [
            'TOOL: echo {"text": "hello from the tool"}',
            "Done: hello from the tool",
        ]
    )
    agent = Agent(model=lambda messages: next(scripted), tools=[echo_tool()])
    print(agent.run("Say hello using the echo tool."))

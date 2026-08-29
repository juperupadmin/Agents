"""Call a published Copilot Studio agent from Python via Direct Line.

This is the client-side counterpart of ``agent.py``: instead of running the
think/tool/observe loop locally, the loop is executed by Copilot Studio's
generative orchestration and this module only exchanges messages with it.

Usage::

    from copilot_studio_client import DirectLineClient

    client = DirectLineClient(secret=os.environ["DIRECT_LINE_SECRET"])
    print(client.ask("Echo 'hello' back to me."))

The client depends only on the standard library. Network access is isolated in
``_http_json`` so it can be replaced in tests. ``timeout`` bounds how long the
client waits for the agent to reply, while ``http_timeout`` bounds each
individual HTTP request.
"""

from __future__ import annotations

import functools
import json
import time
import urllib.error
import urllib.request
from typing import Callable, Dict, List, Optional

DEFAULT_ENDPOINT = "https://directline.botframework.com/v3/directline"
DEFAULT_HTTP_TIMEOUT = 30.0


class DirectLineError(RuntimeError):
    """Raised when the Direct Line channel cannot fulfil a request."""


HttpJson = Callable[[str, str, Dict[str, str], Optional[dict]], dict]


def _http_json(
    url: str,
    method: str,
    headers: Dict[str, str],
    payload: Optional[dict],
    http_timeout: float = DEFAULT_HTTP_TIMEOUT,
) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, method=method)
    for key, value in headers.items():
        request.add_header(key, value)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=http_timeout) as response:
            body = response.read().decode("utf-8")
    except urllib.error.URLError as exc:  # network, DNS, HTTP errors
        raise DirectLineError(f"Direct Line request failed: {exc}") from exc
    return json.loads(body) if body else {}


class DirectLineClient:
    """A thin Direct Line 3.0 client for one conversation with an agent."""

    def __init__(
        self,
        secret: str,
        endpoint: str = DEFAULT_ENDPOINT,
        user_id: str = "user1",
        poll_interval: float = 1.0,
        timeout: float = 60.0,
        http_timeout: float = DEFAULT_HTTP_TIMEOUT,
        transport: Optional[HttpJson] = None,
    ) -> None:
        if not secret:
            raise ValueError("A Direct Line secret is required")
        if poll_interval <= 0:
            raise ValueError("poll_interval must be positive")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        if http_timeout <= 0:
            raise ValueError("http_timeout must be positive")
        self.secret = secret
        self.endpoint = endpoint.rstrip("/")
        self.user_id = user_id
        self.poll_interval = poll_interval
        self.timeout = timeout
        self._transport = transport or functools.partial(
            _http_json, http_timeout=http_timeout
        )
        self._conversation_id: Optional[str] = None
        self._watermark: Optional[str] = None

    @property
    def _headers(self) -> Dict[str, str]:
        return {"Authorization": "Bearer " + self.secret}

    def start_conversation(self) -> str:
        """Open a conversation and return its id."""
        result = self._transport(
            f"{self.endpoint}/conversations", "POST", self._headers, None
        )
        conversation_id = result.get("conversationId")
        if not conversation_id:
            raise DirectLineError("Direct Line did not return a conversation id")
        self._conversation_id = conversation_id
        self._watermark = None
        return conversation_id

    def send(self, text: str) -> None:
        """Send a user message to the agent."""
        conversation_id = self._conversation_id or self.start_conversation()
        self._transport(
            f"{self.endpoint}/conversations/{conversation_id}/activities",
            "POST",
            self._headers,
            {"type": "message", "from": {"id": self.user_id}, "text": text},
        )

    def receive(self, sleep: Callable[[float], None] = time.sleep) -> List[str]:
        """Poll until the agent replies, returning its message texts."""
        if self._conversation_id is None:
            raise DirectLineError("No active conversation; call send() first")

        deadline = time.monotonic() + self.timeout
        while True:
            url = f"{self.endpoint}/conversations/{self._conversation_id}/activities"
            if self._watermark:
                url = f"{url}?watermark={self._watermark}"
            result = self._transport(url, "GET", self._headers, None)
            self._watermark = result.get("watermark") or self._watermark

            replies = [
                activity.get("text", "")
                for activity in result.get("activities", [])
                if activity.get("type") == "message"
                and activity.get("from", {}).get("id") != self.user_id
                and activity.get("text")
            ]
            if replies:
                return replies
            if time.monotonic() >= deadline:
                raise DirectLineError("Timed out waiting for the agent to reply")
            sleep(self.poll_interval)

    def ask(self, text: str, sleep: Callable[[float], None] = time.sleep) -> str:
        """Send a message and return the agent's reply as a single string."""
        self.send(text)
        return "\n".join(self.receive(sleep=sleep))

import time
import unittest

from copilot_studio_client import DirectLineClient, DirectLineError


class FakeTransport:
    """Records requests and replays scripted Direct Line responses."""

    def __init__(self, responses, repeat_last_forever=None):
        self.responses = list(responses)
        self.repeat_last_forever = repeat_last_forever
        self.calls = []

    def __call__(self, url, method, headers, payload):
        self.calls.append((url, method, headers, payload))
        if not self.responses:
            if self.repeat_last_forever is not None:
                return self.repeat_last_forever
            raise AssertionError("unexpected extra request: %s %s" % (method, url))
        return self.responses.pop(0)


def no_sleep(_seconds):
    return None


class DirectLineClientTest(unittest.TestCase):
    def test_requires_secret(self):
        with self.assertRaises(ValueError):
            DirectLineClient(secret="")

    def test_rejects_invalid_polling_settings(self):
        with self.assertRaises(ValueError):
            DirectLineClient(secret="s", poll_interval=0)
        with self.assertRaises(ValueError):
            DirectLineClient(secret="s", timeout=0)
        with self.assertRaises(ValueError):
            DirectLineClient(secret="s", http_timeout=0)

    def test_ask_starts_conversation_sends_and_reads_reply(self):
        transport = FakeTransport(
            [
                {"conversationId": "abc"},
                {},
                {
                    "watermark": "1",
                    "activities": [
                        {"type": "message", "from": {"id": "user1"}, "text": "hi"},
                        {"type": "message", "from": {"id": "bot"}, "text": "hello"},
                    ],
                },
            ]
        )
        client = DirectLineClient(secret="s", transport=transport)

        self.assertEqual(client.ask("hi", sleep=no_sleep), "hello")

        start_url, start_method, headers, _ = transport.calls[0]
        self.assertTrue(start_url.endswith("/conversations"))
        self.assertEqual(start_method, "POST")
        self.assertEqual(headers["Authorization"], "Bearer s")
        self.assertEqual(transport.calls[1][3]["text"], "hi")

    def test_polls_until_a_reply_arrives_and_uses_watermark(self):
        transport = FakeTransport(
            [
                {"conversationId": "abc"},
                {},
                {"watermark": "3", "activities": []},
                {
                    "watermark": "4",
                    "activities": [
                        {"type": "message", "from": {"id": "bot"}, "text": "done"}
                    ],
                },
            ]
        )
        client = DirectLineClient(secret="s", transport=transport)

        self.assertEqual(client.ask("go", sleep=no_sleep), "done")
        self.assertIn("watermark=3", transport.calls[-1][0])

    def test_missing_conversation_id_raises(self):
        client = DirectLineClient(secret="s", transport=FakeTransport([{}]))
        with self.assertRaises(DirectLineError):
            client.start_conversation()

    def test_receive_without_conversation_raises(self):
        client = DirectLineClient(secret="s", transport=FakeTransport([]))
        with self.assertRaises(DirectLineError):
            client.receive(sleep=no_sleep)

    def test_timeout_raises(self):
        transport = FakeTransport(
            [{"conversationId": "abc"}, {}], repeat_last_forever={"activities": []}
        )
        client = DirectLineClient(
            secret="s", transport=transport, poll_interval=0.001, timeout=0.002
        )
        with self.assertRaises(DirectLineError):
            client.ask("go", sleep=time.sleep)

    def test_multiple_bot_messages_are_joined(self):
        transport = FakeTransport(
            [
                {"conversationId": "abc"},
                {},
                {
                    "activities": [
                        {"type": "message", "from": {"id": "bot"}, "text": "one"},
                        {"type": "typing", "from": {"id": "bot"}},
                        {"type": "message", "from": {"id": "bot"}, "text": "two"},
                    ]
                },
            ]
        )
        client = DirectLineClient(secret="s", transport=transport)
        self.assertEqual(client.ask("go", sleep=no_sleep), "one\ntwo")


if __name__ == "__main__":
    unittest.main()

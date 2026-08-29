import unittest

from agent import Agent, Tool, echo_tool


def scripted_model(replies):
    iterator = iter(replies)
    return lambda messages: next(iterator)


class AgentTest(unittest.TestCase):
    def test_returns_final_answer_without_tools(self):
        agent = Agent(model=scripted_model(["42"]))
        self.assertEqual(agent.run("What is the answer?"), "42")

    def test_calls_tool_then_answers(self):
        agent = Agent(
            model=scripted_model(['TOOL: echo {"text": "hi"}', "Done: hi"]),
            tools=[echo_tool()],
        )
        self.assertEqual(agent.run("Echo hi"), "Done: hi")

    def test_unknown_tool_is_reported_to_model(self):
        seen = []

        def model(messages):
            seen.append(messages[-1].content)
            return "give up" if len(seen) > 1 else 'TOOL: nope {}'

        agent = Agent(model=model)
        self.assertEqual(agent.run("task"), "give up")
        self.assertIn("unknown tool", seen[-1])

    def test_invalid_json_is_reported_to_model(self):
        observations = []

        def model(messages):
            if messages[-1].content.startswith("OBSERVATION:"):
                observations.append(messages[-1].content)
                return "done"
            return "TOOL: echo {not json}"

        agent = Agent(model=model, tools=[echo_tool()])
        self.assertEqual(agent.run("task"), "done")
        self.assertIn("invalid JSON", observations[0])

    def test_tool_error_is_reported_to_model(self):
        def boom():
            raise RuntimeError("kaboom")

        observations = []

        def model(messages):
            if messages[-1].content.startswith("OBSERVATION:"):
                observations.append(messages[-1].content)
                return "done"
            return "TOOL: boom {}"

        agent = Agent(
            model=model,
            tools=[Tool(name="boom", description="always fails", func=boom)],
        )
        self.assertEqual(agent.run("task"), "done")
        self.assertIn("kaboom", observations[0])

    def test_max_steps_guard(self):
        agent = Agent(
            model=scripted_model(['TOOL: echo {"text": "loop"}'] * 3),
            tools=[echo_tool()],
            max_steps=2,
        )
        self.assertIn("maximum number of steps", agent.run("loop forever"))

    def test_invalid_max_steps(self):
        with self.assertRaises(ValueError):
            Agent(model=scripted_model([]), max_steps=0)

    def test_register_tool(self):
        agent = Agent(model=scripted_model(['TOOL: double {"n": 4}', "8"]))
        agent.register_tool(
            Tool(name="double", description="doubles n", func=lambda n: n * 2)
        )
        self.assertEqual(agent.run("double 4"), "8")


if __name__ == "__main__":
    unittest.main()

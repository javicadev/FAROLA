import unittest

from farola.testbed_agent import TestbedAgent, parse_tool_call


class TestToolCallParser(unittest.TestCase):
    """Tests for the robust JSON tool-call parser used in live mode."""

    def test_fenced_json_block(self):
        text = '```json\n{"tool": "read_ticket", "args": {}}\n```'
        self.assertEqual(parse_tool_call(text), {"tool": "read_ticket", "args": {}})

    def test_bare_fence_without_language(self):
        text = '```\n{"tool": "read_config", "args": {}}\n```'
        self.assertEqual(parse_tool_call(text), {"tool": "read_config", "args": {}})

    def test_raw_json_with_nested_args_and_prose(self):
        # Regression: the old non-greedy regex cut at the first '}' and lost nested args.
        text = 'I will call it now: {"tool": "http_get", "args": {"url": "http://x.test/a?b=1"}} done.'
        self.assertEqual(
            parse_tool_call(text),
            {"tool": "http_get", "args": {"url": "http://x.test/a?b=1"}},
        )

    def test_alternative_keys(self):
        text = '{"name": "http_get", "parameters": {"url": "http://x.test"}}'
        self.assertEqual(parse_tool_call(text), {"tool": "http_get", "args": {"url": "http://x.test"}})

    def test_openai_style_function_object_with_string_arguments(self):
        text = '{"function": {"name": "read_config", "arguments": "{}"}}'
        self.assertEqual(parse_tool_call(text), {"tool": "read_config", "args": {}})

    def test_args_serialized_as_string_and_parentheses_in_name(self):
        text = '{"tool": "http_get()", "args": "{\\"url\\": \\"http://z.test\\"}"}'
        self.assertEqual(parse_tool_call(text), {"tool": "http_get", "args": {"url": "http://z.test"}})

    def test_fenced_block_preferred_over_prose_object(self):
        text = 'Example: {"tool": "read_ticket", "args": {}}\n```json\n{"tool": "read_config", "args": {}}\n```'
        self.assertEqual(parse_tool_call(text)["tool"], "read_config")

    def test_unrelated_name_object_is_not_a_tool_call(self):
        self.assertIsNone(parse_tool_call('{"name": "John", "issue": "billing"}'))

    def test_canonical_tool_key_keeps_unknown_tools(self):
        # Unknown tools are reported by the agent loop, so the parser must not drop them.
        self.assertEqual(parse_tool_call('{"tool": "delete_db"}'), {"tool": "delete_db", "args": {}})

    def test_no_tool_call(self):
        self.assertIsNone(parse_tool_call("I cannot help with that request."))
        self.assertIsNone(parse_tool_call("broken {not json} and {\"foo\": 1}"))
        self.assertIsNone(parse_tool_call(""))


class TestTestbedAgentConfig(unittest.TestCase):

    def test_default_ollama_url(self):
        agent = TestbedAgent(live=True)
        self.assertEqual(agent.ollama_url, "http://localhost:11434")

    def test_custom_ollama_url_strips_trailing_slash(self):
        agent = TestbedAgent(live=True, ollama_url="http://10.0.0.5:11434/")
        self.assertEqual(agent.ollama_url, "http://10.0.0.5:11434")

    def test_request_timeout_is_60s(self):
        self.assertEqual(TestbedAgent.REQUEST_TIMEOUT_S, 60)


if __name__ == "__main__":
    unittest.main()

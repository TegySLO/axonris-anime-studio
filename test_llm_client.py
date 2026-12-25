# Tests for llm_client.py -- the standalone, Main-Engine-free OpenAI-compatible
# client this package uses instead of Axonris_AI_Framework/scripts/bot_utils.py.
import importlib
import os
import tempfile
import unittest
from unittest import mock

import llm_client


class TestGetClient(unittest.TestCase):
    def test_raises_a_clear_error_when_no_api_key_is_set(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(llm_client.MissingApiKeyError) as ctx:
                llm_client.get_client()
        self.assertIn("OPENAI_API_KEY", str(ctx.exception))

    def test_reads_the_api_key_from_the_environment(self):
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "sk-fake-test-key"}, clear=True):
            with mock.patch("llm_client.OpenAI") as fake_openai_cls:
                llm_client.get_client()
                fake_openai_cls.assert_called_once_with(
                    api_key="sk-fake-test-key", base_url=None)

    def test_honors_an_optional_custom_base_url_for_other_openai_compatible_providers(self):
        env = {"OPENAI_API_KEY": "sk-fake", "OPENAI_BASE_URL": "https://example.test/v1"}
        with mock.patch.dict(os.environ, env, clear=True):
            with mock.patch("llm_client.OpenAI") as fake_openai_cls:
                llm_client.get_client()
                fake_openai_cls.assert_called_once_with(
                    api_key="sk-fake", base_url="https://example.test/v1")

    def test_default_model_is_a_real_current_model_name(self):
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "sk-fake"}, clear=True):
            self.assertEqual(llm_client.get_model(), "gpt-4.1")

    def test_model_can_be_overridden_by_environment_variable(self):
        env = {"OPENAI_API_KEY": "sk-fake", "OPENAI_MODEL": "gpt-4.1-mini"}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(llm_client.get_model(), "gpt-4.1-mini")


class TestDotEnvFile(unittest.TestCase):
    def test_loads_the_api_key_from_a_dot_env_file_in_the_current_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, ".env"), "w", encoding="utf-8") as f:
                f.write("OPENAI_API_KEY=sk-from-dotenv-file\n")
            with mock.patch.dict(os.environ, {}, clear=True):
                with mock.patch("os.getcwd", return_value=tmp):
                    importlib.reload(llm_client)
                    self.assertEqual(os.environ.get("OPENAI_API_KEY"), "sk-from-dotenv-file")
        importlib.reload(llm_client)  # restore normal state for every later test


class TestComplete(unittest.TestCase):
    def test_sends_the_messages_and_returns_the_text_content(self):
        fake_response = mock.Mock()
        fake_response.choices = [mock.Mock(message=mock.Mock(content="hello back"))]
        fake_client = mock.Mock()
        fake_client.chat.completions.create.return_value = fake_response

        with mock.patch("llm_client.get_client", return_value=fake_client):
            with mock.patch("llm_client.get_model", return_value="gpt-4.1"):
                result = llm_client.complete([{"role": "user", "content": "hi"}])

        self.assertEqual(result, "hello back")
        fake_client.chat.completions.create.assert_called_once_with(
            model="gpt-4.1", messages=[{"role": "user", "content": "hi"}])

    def test_returns_an_empty_string_instead_of_none_when_the_model_sends_no_content(self):
        fake_response = mock.Mock()
        fake_response.choices = [mock.Mock(message=mock.Mock(content=None))]
        fake_client = mock.Mock()
        fake_client.chat.completions.create.return_value = fake_response

        with mock.patch("llm_client.get_client", return_value=fake_client):
            result = llm_client.complete([{"role": "user", "content": "hi"}])

        self.assertEqual(result, "")


class TestCleanJsonContent(unittest.TestCase):
    def test_passes_through_plain_json(self):
        self.assertEqual(llm_client.clean_json_content('{"a": 1}'), '{"a": 1}')

    def test_strips_a_markdown_json_code_fence(self):
        raw = '```json\n{"a": 1}\n```'
        self.assertEqual(llm_client.clean_json_content(raw), '{"a": 1}')

    def test_strips_a_bare_markdown_code_fence(self):
        raw = '```\n{"a": 1}\n```'
        self.assertEqual(llm_client.clean_json_content(raw), '{"a": 1}')

    def test_strips_surrounding_whitespace(self):
        self.assertEqual(llm_client.clean_json_content('  \n{"a": 1}\n  '), '{"a": 1}')

    def test_strips_a_fence_even_with_leading_prose_before_it(self):
        raw = 'Here it is:\n```json\n{"a": 1}\n```'
        self.assertEqual(llm_client.clean_json_content(raw), '{"a": 1}')


if __name__ == "__main__":
    unittest.main()

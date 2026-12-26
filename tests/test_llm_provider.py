import unittest
from unittest.mock import Mock, patch

import requests

from llm_provider import (
    AllProvidersFailed,
    build_provider_chain,
    generate_with_fallback,
    is_model_identity_question,
)


class LLMProviderTests(unittest.TestCase):
    def test_builds_groq_then_gemini_then_free_openrouter_fallbacks(self):
        providers = build_provider_chain(
            "groq-test-key",
            "gemini-test-key",
            "openrouter-test-key",
            "openai/gpt-oss-120b",
        )

        self.assertEqual(
            [provider.name for provider in providers],
            [
                "Groq",
                "Groq",
                "Google Gemini",
                "OpenRouter / Nemotron 3.5 Super VL",
                "OpenRouter / Gemma 4 31B",
                "OpenRouter / Gemma 4 26B",
            ],
        )
        self.assertEqual(providers[0].model, "openai/gpt-oss-120b")
        self.assertEqual(providers[1].model, "openai/gpt-oss-20b")
        self.assertEqual(providers[2].model, "gemini-3.8-flash")
        self.assertTrue(all(provider.model.endswith(":free") for provider in providers[3:]))
        self.assertNotIn("groq-test-key", repr(providers))

    def test_selected_model_becomes_primary_and_remains_in_fallback_chain(self):
        providers = build_provider_chain(
            "groq-test-key",
            "gemini-test-key",
            "openrouter-test-key",
            "google/gemma-4-31b-it:free",
        )

        self.assertEqual(providers[0].model, "google/gemma-4-31b-it:free")
        self.assertEqual(
            [provider.model for provider in providers[1:]],
            [
                "openai/gpt-oss-120b",
                "openai/gpt-oss-20b",
                "gemini-3.8-flash",
                "nvidia/nemotron-3.5-super-vl:free",
                "google/gemma-4-26b-a4b-it:free",
            ],
        )

    def test_detects_model_identity_questions(self):
        self.assertTrue(is_model_identity_question("What model are you using?"))
        self.assertTrue(is_model_identity_question("Are you GPT-4?"))
        self.assertFalse(is_model_identity_question("What is your latest stock pick?"))

    def test_falls_back_after_rate_limit_and_returns_provider_used(self):
        providers = build_provider_chain(
            "groq-test-key",
            "gemini-test-key",
            "",
            "openai/gpt-oss-120b",
        )
        rate_limited = Mock(status_code=429)
        second_rate_limited = Mock(status_code=429)
        successful = Mock(
            status_code=200,
            json=Mock(
                return_value={
                    "choices": [{"message": {"content": "Grounded answer"}}]
                }
            ),
        )
        progress = []

        with patch(
            "llm_provider.requests.post",
            side_effect=[rate_limited, second_rate_limited, successful],
        ) as post:
            result = generate_with_fallback(
                providers,
                [{"role": "user", "content": "Question"}],
                temperature=0.2,
                progress_callback=progress.append,
            )

        self.assertEqual(result.text, "Grounded answer")
        self.assertEqual(result.provider_name, "Google Gemini")
        self.assertEqual(result.model, "gemini-3.8-flash")
        self.assertIn("rate limit or quota exhausted", result.fallback_errors[0])
        self.assertEqual(post.call_count, 3)
        self.assertEqual(
            post.call_args_list[2].kwargs["timeout"],
            (5, 20),
        )
        self.assertEqual(
            post.call_args_list[2].kwargs["json"]["max_tokens"],
            2048,
        )
        self.assertEqual(
            post.call_args_list[2].kwargs["headers"]["Authorization"],
            "Bearer gemini-test-key",
        )
        provider_messages = post.call_args_list[2].kwargs["json"]["messages"]
        identity = next(
            message["content"]
            for message in provider_messages
            if message["role"] == "system"
            and "Current response model" in message["content"]
        )
        self.assertIn("Google Gemini", identity)
        self.assertIn("gemini-3.8-flash", identity)
        self.assertIn("Response received from Google Gemini", progress[-1])

    def test_reports_all_provider_failures_without_exposing_keys(self):
        providers = build_provider_chain(
            "secret-groq",
            "",
            "",
            "openai/gpt-oss-120b",
        )
        with patch(
            "llm_provider.requests.post",
            side_effect=[requests.Timeout(), requests.Timeout()],
        ):
            with self.assertRaises(AllProvidersFailed) as raised:
                generate_with_fallback(
                    providers,
                    [{"role": "user", "content": "Question"}],
                    temperature=0.2,
                )

        self.assertIn("Groq: connection failed", str(raised.exception))
        self.assertNotIn("secret-groq", str(raised.exception))

    def test_skips_empty_provider_responses_and_errors_when_all_are_unusable(self):
        providers = build_provider_chain(
            "",
            "",
            "openrouter-test-key",
            "openai/gpt-oss-120b",
        )
        empty_response = Mock(
            status_code=200,
            json=Mock(return_value={"choices": []}),
        )
        with patch("llm_provider.requests.post", return_value=empty_response):
            with self.assertRaisesRegex(AllProvidersFailed, "returned no usable text"):
                generate_with_fallback(
                    providers,
                    [{"role": "user", "content": "Question"}],
                    temperature=0.2,
                )

    def test_requires_a_configured_provider(self):
        with self.assertRaisesRegex(AllProvidersFailed, "No model provider"):
            generate_with_fallback(
                (),
                [{"role": "user", "content": "Question"}],
                temperature=0.2,
            )


if __name__ == "__main__":
    unittest.main()

from types import SimpleNamespace
from unittest.mock import MagicMock

from ai_code_reviewer.analyzer import CodeReviewer, ReviewConfig
from ai_code_reviewer.models.reviewer_model import LLMProvider


def test_openai_telemetry_preserves_text_and_usage():
    reviewer = CodeReviewer(ReviewConfig(model="configured-model"), api_key="test")
    reviewer._client = MagicMock()
    reviewer._client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content='{"issues": []}'))],
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
        model="returned-version",
    )
    result = reviewer.complete_review_prompt("fixture")
    assert result == {"text": '{"issues": []}', "input_tokens": 10, "output_tokens": 5, "model": "returned-version"}
    assert reviewer._call_llm("fixture") == '{"issues": []}'


def test_missing_provider_usage_remains_unknown():
    reviewer = CodeReviewer(ReviewConfig(provider=LLMProvider.LOCAL, model="local"))
    reviewer._client = MagicMock()
    reviewer._client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content='{"issues": []}'))]
    )
    result = reviewer.complete_review_prompt("fixture")
    assert result["input_tokens"] is None
    assert result["output_tokens"] is None
    assert result["model"] is None


def test_anthropic_multiple_text_blocks_and_requested_temperature():
    reviewer = CodeReviewer(ReviewConfig(provider=LLMProvider.ANTHROPIC, model="configured-model", temperature=0.2), api_key="test")
    reviewer._client = MagicMock()
    reviewer._client.messages.create.return_value = SimpleNamespace(
        content=[SimpleNamespace(type="thinking", thinking="hidden"), SimpleNamespace(type="text", text='{"issues":'), SimpleNamespace(type="text", text=' []}')],
        usage=SimpleNamespace(input_tokens=12, output_tokens=6),
        model="returned-version",
    )
    result = reviewer.complete_review_prompt("fixture")
    assert result["text"] == '{"issues": []}'
    assert result["input_tokens"] == 12
    assert reviewer._client.messages.create.call_args.kwargs["temperature"] == 0.2

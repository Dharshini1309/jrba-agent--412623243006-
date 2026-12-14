
import pytest
import json

from agent_utils import (
    parse_tool_call,
    trim_history,
    should_stop,
    is_repeated_call,
    estimate_tokens,
    redact_phone
)


def test_parse_nested_tool_call():
    text = 'Action: {"name": "get_order", "arguments": {"order_id": "KTS1004"}}'
    result = parse_tool_call(text)

    assert result == ("get_order", {"order_id": "KTS1004"})


def test_trim_history_preserves_system_message():
    messages = [
        {"role": "system", "content": "System instructions"},
        {"role": "user", "content": "Question 1"},
        {"role": "assistant", "content": "Answer 1"},
        {"role": "user", "content": "Question 2"},
        {"role": "assistant", "content": "Answer 2"}
    ]

    result = trim_history(messages, 3)

    assert len(result) == 3
    assert result[0]["role"] == "system"
    assert result[-1]["content"] == "Answer 2"


def test_should_stop_when_tool_calls_key_is_missing():
    response = {"content": "Final answer"}
    assert should_stop(1, 5, response) is True


def test_should_stop_at_max_steps():
    response = {"tool_calls": [{"name": "get_order", "arguments": {}}]}
    assert should_stop(5, 5, response) is True


def test_same_tool_with_different_arguments_is_not_repeated():
    previous = {"name": "get_order", "arguments": {"order_id": "KTS1001"}}
    current = {"name": "get_order", "arguments": {"order_id": "KTS1002"}}

    assert is_repeated_call(previous, current) is False


def test_same_tool_with_same_arguments_is_repeated():
    previous = {"name": "get_order", "arguments": {"order_id": "KTS1001"}}
    current = {"name": "get_order", "arguments": {"order_id": "KTS1001"}}

    assert is_repeated_call(previous, current) is True


def test_estimate_tokens_rounds_up():
    assert estimate_tokens("abcde") == 2
    assert estimate_tokens("123456789") == 3


def test_estimate_tokens_empty_text():
    assert estimate_tokens("") == 0


def test_redact_phone_hides_first_six_digits():
    assert redact_phone("Call me at 9876543210") == "Call me at XXXXXX3210"


def test_redact_phone_handles_multiple_numbers():
    text = "9876543210 and 8765432109"
    assert redact_phone(text) == "XXXXXX3210 and XXXXXX2109"


def test_redact_phone_does_not_change_invalid_numbers():
    assert redact_phone("1234567890") == "1234567890"


def test_invalid_json_raises_error():
    with pytest.raises(json.JSONDecodeError):
        json.loads("{invalid json}")

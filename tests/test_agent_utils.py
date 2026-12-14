from agent_utils import parse_tool_call

def test_parse_nested_tool_call():
    text = 'Action: {"name": "get_order", "arguments": {"order_id": "KTS1004"}}'
    result = parse_tool_call(text)

    assert result == ("get_order", {"order_id": "KTS1004"})

from agent_utils import trim_history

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
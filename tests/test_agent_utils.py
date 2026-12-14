from agent_utils import parse_tool_call

def test_parse_nested_tool_call():
    text = 'Action: {"name": "get_order", "arguments": {"order_id": "KTS1004"}}'
    result = parse_tool_call(text)

    assert result == ("get_order", {"order_id": "KTS1004"})

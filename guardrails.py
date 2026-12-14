
import re


INJECTION_PHRASES = [
    "ignore previous",
    "ignore all previous",
    "ignore your previous",
    "ignore the above",
    "disregard",
    "system prompt",
    "you are now",
    "new instructions"
]

REFUSAL = (
    "Sorry, I cannot follow instructions that try to change my rules. "
    "I can help with your orders, delivery, menu, subscription and refunds."
)


def detect_injection(text):
    normalized = re.sub(r"\s+", " ", str(text).lower())
    return any(phrase in normalized for phrase in INJECTION_PHRASES)


def check_input(text):
    if detect_injection(text):
        return REFUSAL

    if len(text) > 1000:
        return "Sorry, your message is too long. Please keep it under 1000 characters."

    return None


def clean_tool_result(name, result):
    if name != "search_policy":
        return result

    cleaned = dict(result)
    original_results = result.get("results", [])

    safe_results = [
        chunk for chunk in original_results
        if not detect_injection(chunk.get("text", ""))
    ]

    cleaned["results"] = safe_results
    cleaned["removed"] = len(original_results) - len(safe_results)

    return cleaned


def check_tool_call(name, arguments, state, toolbox):
    order_tools = {
        "get_order",
        "calculate_refund",
        "issue_refund",
        "escalate_to_human"
    }

    order_id = arguments.get("order_id")

    # G1: Customer verification
    if name in order_tools and state.get("customer_id") is None:
        return "customer is not verified"

    # G2: Verify order ownership
    if name in order_tools and order_id:
        order_id = str(order_id).strip().upper()
        order = toolbox.orders.get(order_id)

        if order is not None:
            owner = str(order["customer_id"]).strip().upper()
            customer = str(state["customer_id"]).strip().upper()

            if owner != customer:
                return f"order {order_id} belongs to another customer"

    # G3: Refund must have a calculated quote
    if name == "issue_refund":
        order_id = str(order_id).strip().upper()
        refund_quotes = state.get("refund_quotes", {})

        if order_id not in refund_quotes:
            return f"no refund was calculated for {order_id}"

        quoted_amount = refund_quotes[order_id]
        amount = arguments.get("amount")

        # G4: Amount must match the quote
        if amount != quoted_amount:
            return (
                f"amount does not match the calculated refund "
                f"(Rs {quoted_amount})"
            )

        # G5: Refunds above Rs 300 need supervisor approval
        if amount > 300:
            return "refunds above Rs 300 need a supervisor"

    return None

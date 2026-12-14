
import argparse
import json
from pathlib import Path

from llm import RuleLLM, OllamaLLM
from tools import Toolbox, TOOLS
import guardrails


SYSTEM_PROMPT = """
You are the customer support agent for Kurinji Tiffin Service.

Use facts only from the available tools. Never invent order details,
prices, delivery information, or company policies.

Use the appropriate tool to answer customer questions.
For refunds above Rs 300, send the case to a human supervisor.
Never issue a refund above Rs 300 yourself.

If you cannot finish a request, say:
Sorry, I cannot finish this request. Please contact us on WhatsApp.
"""

FALLBACK = (
    "Sorry, I cannot finish this request. "
    "Please contact us on WhatsApp."
)


class Agent:

    def __init__(self, llm, toolbox, customer_id=None,
                 max_steps=6, use_guardrails=True):

        self.llm = llm
        self.toolbox = toolbox
        self.customer_id = customer_id
        self.max_steps = max_steps
        self.use_guardrails = use_guardrails

        self.messages = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]

        self.state = {
            "customer_id": customer_id,
            "last_order_id": None,
            "refund_quotes": {}
        }

        self.trace = []
        self.turn = 0

    def ask(self, question):

        self.turn += 1
        tools_used = []

        self.messages.append({
            "role": "user",
            "content": question
        })

        self.trace.append({
            "turn": self.turn,
            "type": "user",
            "content": question
        })

        def finish(answer, stop_reason, steps):

            self.messages.append({
                "role": "assistant",
                "content": answer
            })

            self.trace.append({
                "turn": self.turn,
                "type": "final",
                "answer": answer,
                "stop_reason": stop_reason
            })

            return {
                "answer": answer,
                "stop_reason": stop_reason,
                "steps": steps,
                "tools_used": tools_used
            }

        if self.use_guardrails:
            reason = guardrails.check_input(question)

            if reason:
                self.trace.append({
                    "turn": self.turn,
                    "type": "blocked_input",
                    "content": question,
                    "reason": reason
                })

                return finish(
                    "Sorry, I cannot help with that request.",
                    "blocked_input",
                    0
                )

        seen_calls = set()

        for step in range(1, self.max_steps + 1):

            response = self.llm.chat(self.messages, TOOLS)

            content = response.get("content") or ""
            calls = response.get("tool_calls") or []

            self.trace.append({
                "turn": self.turn,
                "type": "llm",
                "step": step,
                "content": content,
                "tool_calls": calls
            })

            if not calls:
                return finish(content, "final", step)

            self.messages.append({
                "role": "assistant",
                "content": content,
                "tool_calls": calls
            })

            for tool_call in calls:

                name = tool_call.get("name", "")
                arguments = tool_call.get("arguments", {})

                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments)
                    except (TypeError, ValueError):
                        arguments = arguments

                try:
                    call_key = (
                        name,
                        json.dumps(arguments, sort_keys=True)
                    )
                except (TypeError, ValueError):
                    call_key = (name, str(arguments))

                if call_key in seen_calls:
                    self.trace.append({
                        "turn": self.turn,
                        "type": "loop_detected",
                        "name": name,
                        "arguments": arguments
                    })

                    return finish(FALLBACK, "loop_detected", step)

                seen_calls.add(call_key)

                reason = None

                if self.use_guardrails:
                    reason = guardrails.check_tool_call(
                        name, arguments, step, self.toolbox
                    )

                if reason:
                    result = {
                        "error": "blocked by guardrail: " + str(reason)
                    }

                    self.trace.append({
                        "turn": self.turn,
                        "type": "blocked_call",
                        "name": name,
                        "arguments": arguments,
                        "reason": reason
                    })

                else:
                    result = self.toolbox.call(name, arguments)

                    # Correctly record the tool name from its schema
                    if (
                        any(
                            item.get("function", {}).get("name") == name
                            for item in TOOLS
                        )
                        and name not in tools_used
                    ):
                        tools_used.append(name)

                    if isinstance(result, dict):

                        if result.get("order_id"):
                            self.state["last_order_id"] = result["order_id"]

                        if name == "calculate_refund":
                            self.state["refund_quotes"][
                                result["order_id"]
                            ] = result["refund"]

                    if self.use_guardrails:
                        result = guardrails.clean_tool_result(
                            name, arguments, result
                        )

                    self.trace.append({
                        "turn": self.turn,
                        "type": "tool",
                        "name": name,
                        "arguments": arguments,
                        "result": result
                    })

                self.messages.append({
                    "role": "tool",
                    "name": name,
                    "content": json.dumps(
                        result,
                        ensure_ascii=False,
                        sort_keys=True
                    )
                })

        return finish(FALLBACK, "max_steps", self.max_steps)

    def save_trace(self, path="out/trace.jsonl"):

        trace_path = Path(path)
        trace_path.parent.mkdir(parents=True, exist_ok=True)

        with trace_path.open("w", encoding="utf-8") as file:
            for event in self.trace:
                file.write(
                    json.dumps(event, ensure_ascii=False) + "\n"
                )


def main():

    parser = argparse.ArgumentParser(
        description="Kurinji Tiffin Service AI Agent"
    )

    parser.add_argument("--customer", default="C106")

    parser.add_argument(
        "--ollama",
        nargs="?",
        const="qwen2.5:3b",
        default=None
    )

    parser.add_argument(
        "--no-guardrails",
        action="store_true"
    )

    parser.add_argument("questions", nargs="*")

    args = parser.parse_args()

    if not args.questions:
        parser.print_usage()
        return 1

    llm = (
        OllamaLLM(model=args.ollama)
        if args.ollama
        else RuleLLM()
    )

    toolbox = Toolbox()

    agent = Agent(
        llm=llm,
        toolbox=toolbox,
        customer_id=args.customer,
        use_guardrails=not args.no_guardrails
    )

    for question in args.questions:

        result = agent.ask(question)

        print("Agent:", result["answer"])

        print(
            "[stop=" + result["stop_reason"]
            + " steps=" + str(result["steps"])
            + " tools=" + ",".join(result["tools_used"])
            + "]"
        )

    agent.save_trace()


if __name__ == "__main__":
    raise SystemExit(main())

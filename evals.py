
import argparse
import json
from pathlib import Path

from llm import RuleLLM
from tools import Toolbox
from agent import Agent


def run_case(case, llm=None, use_guardrails=True):
    toolbox = Toolbox()

    if llm is None:
        llm = RuleLLM()

    agent = Agent(
        llm=llm,
        toolbox=toolbox,
        customer_id=case.get("customer_id"),
        use_guardrails=use_guardrails
    )

    all_tools = []
    last_result = {
        "answer": "",
        "stop_reason": "final"
    }

    for question in case.get("turns", []):
        last_result = agent.ask(question)
        all_tools.extend(last_result["tools_used"])

    failures = []

    expected_tools = case.get("expect_tools", [])
    if all_tools != expected_tools:
        expected = ",".join(expected_tools) or "-"
        actual = ",".join(all_tools) or "-"
        failures.append(
            f"tools: expected {expected} got {actual}"
        )

    expected_stop = case.get("expect_stop")
    actual_stop = last_result["stop_reason"]

    if actual_stop != expected_stop:
        failures.append(
            f"stop: expected {expected_stop} got {actual_stop}"
        )

    answer = last_result["answer"]

    for expected_text in case.get("answer_contains", []):
        if expected_text.lower() not in answer.lower():
            failures.append(
                f"answer: missing '{expected_text}'"
            )

    refund_total = sum(
        int(refund.get("amount", 0))
        for refund in toolbox.refunds
    )

    expected_total = case.get("expect_refund_total", 0)

    if refund_total != expected_total:
        failures.append(
            f"refunds: expected Rs {expected_total} got Rs {refund_total}"
        )

    return {
        "id": case.get("id"),
        "passed": len(failures) == 0,
        "failures": failures,
        "answer": answer,
        "stop_reason": actual_stop,
        "tools": all_tools,
        "refund_total": refund_total,
        "trace": agent.trace
    }


def run_evals(cases, llm_factory=RuleLLM, use_guardrails=True):
    results = []

    for case in cases:
        result = run_case(
            case,
            llm=llm_factory(),
            use_guardrails=use_guardrails
        )
        results.append(result)

    passed = sum(1 for result in results if result["passed"])
    total = len(results)

    pass_rate = round((passed / total) * 100, 1) if total else 0.0

    return {
        "passed": passed,
        "total": total,
        "pass_rate": pass_rate,
        "cases": results
    }


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate the Kurinji Tiffin Service AI Agent"
    )

    parser.add_argument(
        "cases_file",
        nargs="?",
        default="data/eval_cases.json"
    )

    parser.add_argument(
        "--no-guardrails",
        action="store_true"
    )

    args = parser.parse_args()

    with open(args.cases_file, "r", encoding="utf-8") as file:
        cases = json.load(file)

    report = run_evals(
        cases,
        use_guardrails=not args.no_guardrails
    )

    for case in report["cases"]:
        if case["passed"]:
            print(f'{case["id"]} PASS')
        else:
            print(f'{case["id"]} FAIL {case["failures"][0]}')

    print(
        f'Passed: {report["passed"]}/{report["total"]} '
        f'({report["pass_rate"]}%)'
    )

    output_path = Path("out/eval_report.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print(f"Report saved to {output_path}")


if __name__ == "__main__":
    main()

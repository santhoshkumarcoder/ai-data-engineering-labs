"""Measure accuracy: python -m evals.run  (calls OpenAI; add a number to run only the first N questions)"""

import sys
import time
from collections import Counter
from itertools import permutations
from pathlib import Path

import yaml
from langchain_core.callbacks import get_usage_metadata_callback

from ask_db.database import Database, Result
from ask_db.setup import create

QUESTIONS = Path(__file__).parent / "questions.yaml"


def normal(value):
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float)):
        return float(value)
    return str(value).strip().lower()


def same(a, b) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= 0.0101  # allows rounding to 2 decimals
    return a == b


def sort_key(row):
    # Text first: it is exact, while numbers may differ by rounding.
    return ([str(v) for v in row if not isinstance(v, float)], [v for v in row if isinstance(v, float)])


def matches(expected: Result, actual: Result) -> bool:
    """True if some choice of the actual columns holds the expected rows, in any order.

    Extra columns, other column names and rounding are accepted. Extra or missing rows are not.
    """
    if len(expected.rows) != len(actual.rows) or len(actual.columns) < len(expected.columns):
        return False
    want = sorted((tuple(map(normal, r)) for r in expected.rows), key=sort_key)
    for pick in permutations(range(len(actual.columns)), len(expected.columns)):
        got = sorted((tuple(normal(r[i]) for i in pick) for r in actual.rows), key=sort_key)
        if all(same(a, b) for x, y in zip(want, got) for a, b in zip(x, y)):
            return True
    return False


def judge(case: dict, state: dict, database: Database) -> bool:
    if case.get("decline"):
        return state["status"] == "declined"
    return state["status"] == "answered" and matches(database.run(case["sql"]), state["result"])


def main():
    cases = yaml.safe_load(QUESTIONS.read_text(encoding="utf-8"))
    if len(sys.argv) > 1:
        cases = cases[: int(sys.argv[1])]
    agent, database, model = create()
    passed, seconds, retries = Counter(), [], 0
    with get_usage_metadata_callback() as usage:
        for case in cases:
            kind = "decline" if case.get("decline") else "answer"
            start = time.perf_counter()
            state = agent.invoke({"question": case["question"]})
            seconds.append(time.perf_counter() - start)
            retries += state["attempts"] - 1
            ok = judge(case, state, database)
            passed[kind] += ok
            print(f"{'PASS' if ok else 'FAIL'}  {case['question']}")
            if not ok:
                print(f"      status: {state['status']}\n      sql: {state.get('sql')}\n      answer: {state['answer']}")
    declines = sum(bool(c.get("decline")) for c in cases)
    print(f"\nModel: {model}")
    print(f"Answered correctly: {passed['answer']}/{len(cases) - declines}")
    print(f"Declined correctly: {passed['decline']}/{declines}")
    print(f"Average time: {sum(seconds) / len(seconds):.1f}s, retries: {retries}")
    for name, tokens in usage.usage_metadata.items():
        print(f"Tokens ({name}): {tokens['input_tokens']} in, {tokens['output_tokens']} out")


if __name__ == "__main__":
    main()

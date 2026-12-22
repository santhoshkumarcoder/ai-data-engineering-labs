"""Command line: python -m ask_db "Which category earned the most in 2026?" """

import sys

from ask_db.setup import create


def main():
    question = " ".join(sys.argv[1:]).strip()
    if not question:
        raise SystemExit('Usage: python -m ask_db "your question"')
    agent, _, _ = create()
    state = agent.invoke({"question": question})
    print(state["answer"])
    if state.get("sql"):
        print(f"\nSQL ({state['attempts']} attempt(s)):\n{state['sql']}")


if __name__ == "__main__":
    main()

"""Agent flow with a scripted model and the real database. No OpenAI calls."""

from langchain_core.messages import AIMessage

from ask_db.agent import MAX_ATTEMPTS, SqlDraft, build_agent


class ScriptedModel:
    """Returns prepared drafts in order and records what it was asked."""

    def __init__(self, *drafts):
        self.drafts, self.prompts, self.explained = list(drafts), [], []

    def with_structured_output(self, _schema):
        return self

    def invoke(self, messages):
        if "query result" in messages[0][1]:
            self.explained.append(messages[1][1])
            return AIMessage("Here is the answer.")
        self.prompts.append(messages)
        return self.drafts.pop(0)


def draft(sql):
    return SqlDraft(can_answer=True, sql=sql, reason="")


def ask(database, *drafts):
    model = ScriptedModel(*drafts)
    return build_agent(model, database).invoke({"question": "How many {orders}?"}), model


def test_answers_from_the_query_result(database):
    state, model = ask(database, draft("SELECT count(*) AS n FROM orders;"))
    assert (state["status"], state["attempts"]) == ("answered", 1)
    assert state["result"].rows == [(3000,)]
    assert "n\n3000" in model.explained[0]


def test_retries_with_the_database_error(database):
    state, model = ask(database, draft("SELECT total FROM orders"), draft("SELECT count(*) FROM orders"))
    assert (state["status"], state["attempts"]) == ("answered", 2)
    assert 'column "total" does not exist' in model.prompts[1][-1][1]


def test_unsafe_query_never_runs(database):
    state, _ = ask(database, *[draft("DELETE FROM orders")] * MAX_ATTEMPTS)
    assert (state["status"], state["attempts"]) == ("failed", MAX_ATTEMPTS)
    assert state["result"] is None
    assert database.run("SELECT count(*) FROM orders").rows == [(3000,)]


def test_declines_without_touching_the_database(database):
    state, _ = ask(database, SqlDraft(can_answer=False, sql="", reason="There is no ad data."))
    assert (state["status"], state["answer"]) == ("declined", "There is no ad data.")


def test_large_results_are_marked_as_partial(database):
    _, model = ask(database, draft("SELECT order_id FROM orders"))
    assert "Only the first 50 rows" in model.explained[0]

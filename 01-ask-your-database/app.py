"""Web page: streamlit run app.py"""

import streamlit as st

from ask_db.setup import create

EXAMPLES = [
    "Which product category earned the most revenue in 2026?",
    "How did monthly revenue change over the last 6 months?",
    "Which 5 products are returned most often, and why?",
]

st.set_page_config(page_title="Ask Your Database", page_icon=":material/database:")
st.title("Ask Your Database")
st.caption("Ask a business question about the online store. The agent writes a read-only query, checks it, "
           "runs it and explains the answer.")


@st.cache_resource
def load():
    return create()


try:
    agent, database, model = load()
except SystemExit as problem:  # missing settings
    st.error(str(problem))
    st.stop()

with st.sidebar:
    st.subheader("What the agent can see")
    st.text(database.description)
    st.caption(f"Model: {model}")

picked = st.pills("Examples", EXAMPLES, label_visibility="collapsed")
with st.form("ask"):
    question = st.text_input("Your question", value=picked or "")
    submitted = st.form_submit_button("Ask", type="primary")

if submitted and question.strip():
    with st.spinner("Working on it"):
        state = agent.invoke({"question": question.strip()})
    if state["status"] == "answered":
        # Escape $ so amounts are not rendered as math.
        st.markdown(state["answer"].replace("$", "\\$"))
        result = state["result"]
        st.dataframe([dict(zip(result.columns, row)) for row in result.rows], hide_index=True)
        if result.truncated:
            st.caption(f"Showing the first {len(result.rows)} rows.")
        with st.expander(f"SQL (attempt {state['attempts']})"):
            st.code(state["sql"], language="sql")
    elif state["status"] == "declined":
        st.info(state["answer"])
    else:
        st.error(state["answer"])

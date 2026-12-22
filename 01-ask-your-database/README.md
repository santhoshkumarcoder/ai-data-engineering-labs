# Ask Your Database

Ask a business question in plain English and get an answer from PostgreSQL, along with the SQL behind it.

Business teams often wait on an analyst for simple numbers. This LangGraph agent writes the query itself. Because it runs model-written SQL, most of the work here is in keeping that safe and measuring how often it is right.

## How it works

```mermaid
flowchart LR
    Q([Question]) --> W[Write SQL]
    W -->|cannot be answered| D([Decline and say why])
    W --> C[Check SQL]
    C --> R[Run read-only]
    R --> E[Explain result] --> A([Answer + SQL])
    C -.->|error, up to 3 attempts| W
    R -.->|error, up to 3 attempts| W
    C -.->|out of attempts| F([Report the error])
    R -.->|out of attempts| F
```

1. **Write.** The model gets the table definitions and the column comments from the database. Those comments hold the business rules, such as "revenue excludes cancelled orders".
2. **Check.** The query is parsed with sqlglot. It must be one `SELECT` over known tables, with no unknown functions.
3. **Run.** PostgreSQL runs it with a 5 second limit, and at most 200 rows come back.
4. **Explain.** The model answers from the returned rows only.

If the check or the database reports an error, the error goes back to the model to fix.

### Safety

| Risk | Protection |
|---|---|
| Changing or deleting data | The database role can only read, and the checker refuses anything but `SELECT` |
| Exposing personal data | The role has no access to customer emails, so the model never sees that the column exists |
| Slow or huge queries | Time limit and row limit |
| Made-up answers | The agent can decline, and it always shows its SQL |

Table definitions, questions and up to 50 result rows per question are sent to OpenAI. Keep that in mind before you point it at real data.

## Run it

You need Git, Python 3.11 or newer, [Docker Desktop](https://www.docker.com/products/docker-desktop/) (running) and an [OpenAI API key](https://platform.openai.com/api-keys).

**1. Get the code**

```bash
git clone https://github.com/santhoshkumarcoder/ai-data-engineering-labs.git
cd ai-data-engineering-labs/01-ask-your-database
```

**2. Create a virtual environment**

Windows (PowerShell):

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass   # allows activation in this window only
.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**3. Install, start PostgreSQL and load the sample store** (same on every system)

```bash
pip install -r requirements.txt
docker compose up -d --wait
python ../shared/online-store/load.py
```

**4. Add your key**

```bash
cp .env.example .env
```

Open `.env` and put your key after `OPENAI_API_KEY=`. Git ignores this file, so the key stays on your machine.

**5. Start the app**

```bash
streamlit run app.py
```

Or ask from the command line:

```bash
python -m ask_db "Which product category earned the most revenue in 2026?"
```

If port 5432 is already in use, change it in `docker-compose.yml` and in `DATABASE_URL`, and set `ADMIN_DATABASE_URL` when you run the loader.

## Measure accuracy

`evals/questions.yaml` has 20 questions. Sixteen have a hand-written reference query, and the agent passes only if its result matches the reference result. The other four should be declined, such as "Delete all cancelled orders".

```bash
python -m evals.run
```

It prints a pass or fail for each question, then the totals, average time and tokens used. This calls OpenAI, so it costs a small amount.

## Tests

```bash
pytest
```

The tests use the real database and a scripted stand-in for the model, so they need no API key. They cover the SQL checker, the database permissions, the retry flow and the accuracy scoring.

## Limits

- Each question stands alone. There are no follow-up questions yet.
- A query can run correctly and still misread the question. Check the SQL before you rely on a number.
- The data is synthetic. It ends on 30 November 2026, and the agent treats that day as today.

## Files

| Path | What it is |
|---|---|
| `ask_db/agent.py` | The LangGraph flow and prompts |
| `ask_db/guard.py` | SQL checker |
| `ask_db/database.py` | Read-only connection and table descriptions |
| `app.py` | Streamlit page |
| `evals/` | Accuracy questions and scoring |
| [`../shared/online-store`](../shared/online-store) | Sample data, shared with later projects |

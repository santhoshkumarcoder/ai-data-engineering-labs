"""Builds the agent from environment variables."""

import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from ask_db.agent import build_agent
from ask_db.database import Database

DEFAULT_MODEL = "gpt-6-luna"


def load_settings() -> tuple[str, str]:
    load_dotenv()
    if not os.environ.get("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY is not set. Copy .env.example to .env and add your key.")
    if not os.environ.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL is not set. Copy .env.example to .env.")
    return os.environ["DATABASE_URL"], os.environ.get("OPENAI_MODEL") or DEFAULT_MODEL


def create():
    """Return (agent, database, model name)."""
    url, model = load_settings()
    database = Database(url)
    llm = ChatOpenAI(model=model, reasoning_effort="low", timeout=60, max_retries=2)
    return build_agent(llm, database), database, model

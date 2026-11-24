"""The one place that knows which model and provider we use (same pattern as LangChain 2)."""

import os
from contextvars import ContextVar

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = os.getenv("MODEL", "openai/gpt-4o-mini")

# Scenario Lab only: a simulated model failure for the current run (see agent/simulate.py). A context
# variable, not a global, so one simulated run never affects another request.
SIMULATE: ContextVar[str | None] = ContextVar("simulate", default=None)


def get_llm(temperature: float = 0) -> ChatOpenAI:
    if mode := SIMULATE.get():
        from agent.simulate import fake_llm

        return fake_llm(mode)
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY is not set. Locally: put it in .env. On Vercel: add it under Settings, Environment Variables."
        )
    return ChatOpenAI(
        model=DEFAULT_MODEL,
        api_key=api_key,
        base_url=OPENROUTER_BASE_URL,
        temperature=temperature,
    )

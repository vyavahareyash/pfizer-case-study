"""Simulated model failures for the Scenario Lab. Each mode stands in for the model in one run, offline, so
the lab can show the guardrails catching failures the real model cannot be made to produce on demand.
Results from these runs are labelled "simulated failure" on screen.
"""

from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage

from agent.extract import BATCH, EmailRead, LineRead

MODES = {
    "model_off": "Model not configured (no API key)",
    "invented_number": "Model's explanation contains a number that is not in the check results",
    "bad_output": "Model returns output that does not fit the form, twice",
    "field_not_in_email": "Model reads a quantity that is not written in the email",
    "provider_timeout": "Provider times out while explaining",
    "code_only": "No model call: template explanations, to test code decisions quickly (not a failure)",
}


class _Reader:
    def __init__(self, mode):
        self.mode = mode

    def invoke(self, messages):
        if self.mode == "bad_output":
            raise OutputParserException(
                "Simulated: model output did not match the EmailRead form"
            )
        body = messages[-1][1]
        batches = BATCH.findall(body.upper())
        # A plausible reading with an invented quantity: 999 strips appears nowhere in the email.
        return EmailRead(
            kind="claim",
            lines=[
                LineRead(batch_as_written=b, qty_as_written="999 strips")
                for b in batches[:1]
            ],
        )


class _FakeLLM:
    def __init__(self, mode):
        self.mode = mode

    def with_structured_output(self, schema):
        return _Reader(self.mode)

    def invoke(self, messages):
        if self.mode == "provider_timeout":
            raise TimeoutError("Simulated: provider did not answer in time")
        if self.mode == "invented_number":
            return AIMessage(content="Approve the credit note for 9999 packs today.")
        return AIMessage(content="")

    def batch(self, inputs, config=None, return_exceptions=False):
        out = []
        for msgs in inputs:
            try:
                out.append(self.invoke(msgs))
            except Exception as err:
                if not return_exceptions:
                    raise
                out.append(err)
        return out


def fake_llm(mode: str):
    if mode not in MODES:
        raise KeyError(f"Unknown simulate mode {mode}")
    if mode in ("model_off", "code_only"):
        raise ValueError("Simulated: OPENROUTER_API_KEY is not set")
    return _FakeLLM(mode)

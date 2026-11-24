"""Saved runs and the run record: what produced a result and what it cost."""

import json

from fastapi.testclient import TestClient

import agent.allocation as A
from agent import runs
from app import app


def _no_key():
    raise ValueError("no key")


def test_record_names_model_prompts_data_and_commit(monkeypatch):
    monkeypatch.setattr(A, "get_llm", _no_key)
    r = runs.run_part("allocation", {"as_of": __import__("datetime").date(2026, 9, 30)})
    rec = r["record"]
    assert rec["part"] == "allocation" and rec["schedule"].startswith("monthly")
    assert (
        set(rec["prompts"]) == {"explain_allocation"}
        and len(rec["prompts"]["explain_allocation"]) == 12
    )
    files = {f["file"]: f["rows"] for f in rec["data_files"]}
    assert files["cnf_stock_snapshot.csv"] == 5015
    assert rec["model_calls"] == 0 and rec["tokens_and_cost"]["input_tokens"] == 0
    assert rec["code_commit"]
    assert r["result"]["summary"]["stranded"] == 14


def test_prompt_stamp_changes_when_the_prompt_changes():
    stamp = runs._short_hash(A.EXPLAIN.encode())
    assert stamp != runs._short_hash((A.EXPLAIN + " ").encode())


def test_saved_runs_are_listed_and_loaded(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "RUNS", tmp_path)
    run = {
        "record": {"part": "schemes", "params": {"quarter": "FY27Q2"}},
        "result": {"items": []},
    }
    runs.save(run, "FY27Q2")
    assert runs.list_runs()[0]["run_id"] == "FY27Q2"
    assert runs.load_run("schemes")["result"] == {"items": []}
    assert (
        runs.load_run("schemes", "../../app") is None
    )  # only saved run names, no path tricks
    assert runs.load_run("nope") is None
    assert (
        json.loads((tmp_path / "schemes" / "FY27Q2.json").read_text())["record"]["part"]
        == "schemes"
    )


def test_runs_api_and_live_record(monkeypatch):
    monkeypatch.setattr(A, "get_llm", _no_key)
    c = TestClient(app)
    assert c.get("/api/runs/nope/latest").status_code == 404
    live = c.post("/api/allocation", json={"as_of": "2026-09-30"}).json()
    assert live["record"]["part"] == "allocation" and live["summary"]["moves"] == 23

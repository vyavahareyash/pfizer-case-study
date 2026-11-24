"""The check set (checks/check_set.csv): every scenario that does not need the model runs on every commit.
Email scenarios need the model to read the email; they run in the saved lab run (run_batch --part scenarios)."""

import pytest
from fastapi.testclient import TestClient

from agent import scenarios as S
from agent.llm import SIMULATE
from app import app

OFFLINE = [r["id"] for r in S.catalog() if r["needs_model"] == "no"]


def test_catalog_is_well_formed():
    rows = S.catalog()
    assert len({r["id"] for r in rows}) == len(rows)
    assert {r["part"] for r in rows} == {"A", "B", "C", "F"}
    assert all(r["expected"] and r["why"] and r["source"] for r in rows)


@pytest.mark.parametrize("scenario_id", OFFLINE)
def test_offline_scenario_matches_expected(scenario_id):
    r = S.run_scenario(scenario_id, model_available=False)
    failed = [c for c in r["comparisons"] if not c["ok"]]
    assert r["status"] == "PASS", failed


def test_comparison_can_fail():
    facts = {"verdict": "REJECT", "check:window_text": "Raised 91 days after expiry"}
    assert not S._compare({"verdict": "ELIGIBLE"}, facts)[0]["ok"]
    assert S._compare({"check:window_contains": "91 days"}, facts)[0]["ok"]
    assert not S._compare({"check:window_contains": "90 days"}, facts)[0]["ok"]


def test_simulation_is_scoped_to_one_run():
    S.run_scenario("F-03", model_available=False)
    assert (
        SIMULATE.get() is None
    )  # reset after the scenario, never leaks into the next request


def test_email_scenarios_skip_without_a_model():
    r = S.run_scenario("A-01", model_available=False)
    assert r["status"] == "SKIPPED"
    assert S.score([r]) == {
        "agreed_run": 0,
        "agreed_passed": 0,
        "drafts_run": 0,
        "drafts_passed": 0,
        "skipped": 1,
    }


def test_scenario_api():
    c = TestClient(app)
    listed = c.get("/api/scenarios").json()
    assert len(listed) == len(S.catalog())
    r = c.post("/api/scenarios/B-06/run").json()
    assert (
        r["status"] == "PASS"
        and r["output"]["batch_no"] == "E2520531"
        and r["record"]["part"] == "allocation"
    )
    assert c.post("/api/scenarios/Z-99/run").status_code == 404

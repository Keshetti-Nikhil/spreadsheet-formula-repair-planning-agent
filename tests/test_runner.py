import json

from sfr.runner import run
from sfr.types import DataSpec, Strategy


def test_end_to_end_smoke(tmp_path) -> None:
    run(tmp_path / "out", DataSpec(n_tasks=40, seed=3))
    data = json.loads((tmp_path / "out" / "summary.json").read_text())
    assert len(data["results"]) == len(Strategy)
    for r in data["results"]:
        assert 0.0 <= r["repair_success"] <= 1.0
        assert 0.0 <= r["silent_wrong_rate"] <= 1.0


def test_test_driven_reduces_silent_wrong(tmp_path) -> None:
    summary = run(tmp_path / "out", DataSpec(n_tasks=120, seed=5))
    by = {r["strategy"]: r for r in summary["results"]}
    # using the tests as a correctness oracle must cut the silently-wrong rate
    # below the error-feedback strategy that only checks for the absence of errors
    assert (
        by[Strategy.TEST_DRIVEN.value]["silent_wrong_rate"]
        < by[Strategy.ERROR_FEEDBACK.value]["silent_wrong_rate"]
    )

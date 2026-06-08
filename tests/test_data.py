import pytest

from sfr.data.engine import evaluate
from sfr.data.generate import generate
from sfr.types import DataSpec

SPEC = DataSpec(n_tasks=40, seed=2)


@pytest.mark.parametrize("seed", [2, 13])
def test_deterministic(seed: int) -> None:
    a = generate(DataSpec(n_tasks=20, seed=seed))
    b = generate(DataSpec(n_tasks=20, seed=seed))
    assert [t.buggy_indices for t in a] == [t.buggy_indices for t in b]


def test_true_sheet_has_no_errors() -> None:
    for task in generate(SPEC):
        vals = evaluate(task.true_cells)
        assert all(v is not None for v in vals)


def test_bugs_actually_change_something() -> None:
    for task in generate(SPEC):
        true_vals = evaluate(task.true_cells)
        buggy_vals = evaluate(task.buggy_cells)
        # at least one buggy cell differs from the truth (wrong value or error)
        assert any(true_vals[i] != buggy_vals[i] for i in task.buggy_indices)


def test_assertions_are_formula_cells() -> None:
    for task in generate(SPEC):
        for a in task.assertion_indices:
            assert not task.true_cells[a].is_const

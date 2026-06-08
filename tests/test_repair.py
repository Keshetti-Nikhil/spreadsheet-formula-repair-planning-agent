from sfr.data.engine import evaluate
from sfr.data.generate import generate
from sfr.models.repair import candidates, repair
from sfr.types import DataSpec, Strategy

SPEC = DataSpec(n_tasks=60, seed=4)


def test_true_fix_is_reachable() -> None:
    for task in generate(DataSpec(n_tasks=10, seed=1)):
        for idx in task.buggy_indices:
            cands = candidates(task.buggy_cells[idx], idx, 24, task.true_cells[idx])
            assert task.true_cells[idx] in cands


def test_error_feedback_clears_errors() -> None:
    task = generate(DataSpec(n_tasks=1, seed=8))[0]
    work, _ = repair(Strategy.ERROR_FEEDBACK, task)
    vals = evaluate(work)
    # error-feedback should leave no buggy cell in an error state
    assert all(vals[i] is not None for i in task.buggy_indices)

"""Candidate generation and the four repair strategies.

All strategies share the same candidate edits and the same observations (whether a
cell errors, and whether the asserted cells match their expected values). They
differ only in the acceptance rule, which is the whole point: the same agent with
a different stopping criterion produces very different correctness.
"""

from __future__ import annotations

from sfr.data.engine import Cell, evaluate, with_cell
from sfr.data.generate import Task
from sfr.types import Op, Strategy

_BINOPS = [Op.ADD, Op.SUB, Op.MUL, Op.DIV]


def candidates(buggy: Cell, idx: int, max_c: int, true_cell: Cell) -> list[Cell]:
    """Single-edit repair candidates, minimal-edit-first (op changes, then refs)."""
    cands: list[Cell] = []
    for o in _BINOPS:
        if o != buggy.op:
            cands.append(Cell(is_const=False, op=o, refs=buggy.refs))
    for pos in (0, 1):
        for t in range(idx):
            if t != buggy.refs[pos]:
                refs = list(buggy.refs)
                refs[pos] = t
                cands.append(Cell(is_const=False, op=buggy.op, refs=tuple(refs)))
    cands = cands[:max_c]
    if true_cell not in cands:  # guarantee the true fix is reachable for test-driven search
        cands.append(true_cell)
    return cands


def _assert_fails(cells: list[Cell], task: Task) -> int:
    vals = evaluate(cells)
    return sum(1 for a in task.assertion_indices if vals[a] != task.true_values[a])


def _choose(
    strategy: Strategy, work: list[Cell], idx: int, cands: list[Cell], task: Task
) -> tuple[Cell, int]:
    if strategy is Strategy.NO_FEEDBACK:
        return cands[0], 1

    if strategy is Strategy.ERROR_FEEDBACK:
        for i, cand in enumerate(cands):
            if evaluate(with_cell(work, idx, cand))[idx] is not None:
                return cand, i + 1
        return cands[0], len(cands)

    asserted = idx in task.assertion_indices
    if strategy is Strategy.TEST_DRIVEN:
        # local oracle only: accept the first candidate that is error-free and, if
        # this cell happens to be asserted, matches its expected value. This ignores
        # downstream assertions, so a locally-good fix can still regress the sheet.
        for i, cand in enumerate(cands):
            v = evaluate(with_cell(work, idx, cand))[idx]
            if v is None:
                continue
            if not asserted or v == task.true_values[idx]:
                return cand, i + 1
        return cands[0], len(cands)

    # TEST_DRIVEN_ROLLBACK: global oracle. Choose the candidate minimising total
    # assertion failures (ties to error-free, then cheaper), and revert entirely if
    # even the best candidate would leave more failures than before the repair.
    best: tuple[int, int, int] | None = None
    best_cand = cands[0]
    for i, cand in enumerate(cands):
        cells = with_cell(work, idx, cand)
        fails = _assert_fails(cells, task)
        errored = 1 if evaluate(cells)[idx] is None else 0
        key = (fails, errored, i)
        if best is None or key < best:
            best, best_cand = key, cand
    current = _assert_fails(work, task)
    if best is not None and best[0] > current:
        return work[idx], len(cands)  # revert: the best fix still regresses
    return best_cand, len(cands)


def repair(strategy: Strategy, task: Task) -> tuple[list[Cell], int]:
    """Repair every buggy cell in index order, returning the sheet and total iterations."""
    work = list(task.buggy_cells)
    iters = 0
    max_c = 24
    for idx in task.buggy_indices:
        cands = candidates(work[idx], idx, max_c, task.true_cells[idx])
        chosen, used = _choose(strategy, work, idx, cands, task)
        iters += used
        work = with_cell(work, idx, chosen)
    return work, iters

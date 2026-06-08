"""Deterministic generator of buggy spreadsheets for the repair bench."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from sfr.data.engine import Cell, evaluate
from sfr.types import DataSpec, Op

_BINOPS = [Op.ADD, Op.SUB, Op.MUL, Op.DIV]


@dataclass
class Task:
    true_cells: list[Cell]
    buggy_cells: list[Cell]
    buggy_indices: list[int]
    assertion_indices: list[int]
    true_values: list[int | None]


def _build_sheet(rng: np.random.Generator, n_cells: int) -> list[Cell]:
    n_const = max(3, n_cells // 3)
    cells: list[Cell] = []
    for i in range(n_cells):
        if i < n_const:
            # include a zero so div-by-zero bugs are expressible
            v = 0 if i == n_const - 1 else int(rng.integers(1, 9))
            cells.append(Cell(is_const=True, value=v))
            continue
        r1, r2 = (int(x) for x in rng.choice(i, size=2, replace=False))
        op = _BINOPS[int(rng.integers(0, len(_BINOPS)))]
        vals = evaluate(cells)
        if op is Op.DIV and (vals[r2] == 0 or vals[r2] is None):
            op = Op.ADD  # keep the true sheet error-free
        cells.append(Cell(is_const=False, op=op, refs=(r1, r2)))
    return cells


def _inject_bug(
    rng: np.random.Generator, cells: list[Cell], idx: int, values: list[int | None]
) -> Cell:
    # three single-edit bug kinds, each reversible by a single candidate edit so
    # the true fix is always reachable; values is unused but kept for signature parity
    _ = values
    cell = cells[idx]
    kind = int(rng.integers(0, 3))
    if kind == 0:  # wrong reference (often no error, just a wrong value)
        pos = int(rng.integers(0, 2))
        choices = [j for j in range(idx) if j != cell.refs[pos]]
        refs = list(cell.refs)
        refs[pos] = choices[int(rng.integers(0, len(choices)))]
        return Cell(is_const=False, op=cell.op, refs=tuple(refs))
    if kind == 1:  # wrong operator (never errors, always a wrong value)
        others = [o for o in _BINOPS if o != cell.op]
        return Cell(is_const=False, op=others[int(rng.integers(0, len(others)))], refs=cell.refs)
    # dangling reference (#REF error)
    refs = list(cell.refs)
    refs[int(rng.integers(0, 2))] = -1
    return Cell(is_const=False, op=cell.op, refs=tuple(refs))


def generate(spec: DataSpec) -> list[Task]:
    rng = np.random.default_rng(spec.seed)
    tasks: list[Task] = []
    for _ in range(spec.n_tasks):
        true_cells = _build_sheet(rng, spec.n_cells)
        true_values = evaluate(true_cells)
        formula_idx = [i for i, c in enumerate(true_cells) if not c.is_const]
        n_assert = max(1, int(len(formula_idx) * spec.assertion_frac))
        assertion_indices = sorted(
            int(x) for x in rng.choice(formula_idx, size=n_assert, replace=False)
        )
        bug_idx = sorted(
            int(x)
            for x in rng.choice(formula_idx, size=min(spec.n_bugs, len(formula_idx)), replace=False)
        )
        buggy = list(true_cells)
        for b in bug_idx:
            buggy[b] = _inject_bug(rng, true_cells, b, true_values)
        tasks.append(
            Task(
                true_cells=true_cells,
                buggy_cells=buggy,
                buggy_indices=bug_idx,
                assertion_indices=assertion_indices,
                true_values=true_values,
            )
        )
    return tasks

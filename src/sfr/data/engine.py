"""A tiny deterministic spreadsheet engine.

Cells form a DAG: a formula cell references only lower-indexed cells, so a single
forward pass evaluates the sheet. Errors (#REF from a dangling reference, #DIV/0)
propagate to every dependent cell, exactly as in a real spreadsheet.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from sfr.types import Op

ERROR = None  # sentinel: a cell value of None means it is in an error state


@dataclass(frozen=True)
class Cell:
    is_const: bool
    value: int = 0  # for constants
    op: Op = Op.IDENT  # for formulas
    refs: tuple[int, ...] = ()  # indices of referenced cells (all < this cell's index)


def evaluate(cells: list[Cell]) -> list[int | None]:
    """Return each cell's value, or None where the cell is in an error state."""
    out: list[int | None] = []
    for c in cells:
        if c.is_const:
            out.append(c.value)
            continue
        # any dangling or errored reference poisons this cell
        vals: list[int] = []
        bad = False
        for r in c.refs:
            if r < 0 or r >= len(out) or out[r] is None:
                bad = True
                break
            vals.append(out[r])  # type: ignore[arg-type]
        if bad:
            out.append(ERROR)
            continue
        out.append(_apply(c.op, vals))
    return out


def _apply(op: Op, vals: list[int]) -> int | None:
    if op is Op.IDENT:
        return vals[0] if vals else ERROR
    if len(vals) < 2:
        return ERROR
    a, b = vals[0], vals[1]
    if op is Op.ADD:
        return a + b
    if op is Op.SUB:
        return a - b
    if op is Op.MUL:
        return a * b
    if op is Op.DIV:
        return None if b == 0 else a // b
    return ERROR


def with_cell(cells: list[Cell], idx: int, new: Cell) -> list[Cell]:
    """Return a copy of the sheet with one cell replaced."""
    out = list(cells)
    out[idx] = replace(new)
    return out

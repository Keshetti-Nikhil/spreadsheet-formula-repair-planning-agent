from sfr.data.engine import Cell, evaluate, with_cell
from sfr.types import Op


def test_constants_and_add() -> None:
    cells = [
        Cell(is_const=True, value=3),
        Cell(is_const=True, value=4),
        Cell(is_const=False, op=Op.ADD, refs=(0, 1)),
    ]
    assert evaluate(cells) == [3, 4, 7]


def test_div_by_zero_is_error_and_propagates() -> None:
    cells = [
        Cell(is_const=True, value=5),
        Cell(is_const=True, value=0),
        Cell(is_const=False, op=Op.DIV, refs=(0, 1)),
        Cell(is_const=False, op=Op.ADD, refs=(0, 2)),
    ]
    vals = evaluate(cells)
    assert vals[2] is None
    assert vals[3] is None  # error propagates to dependents


def test_dangling_reference_is_error() -> None:
    cells = [Cell(is_const=True, value=5), Cell(is_const=False, op=Op.IDENT, refs=(-1,))]
    assert evaluate(cells)[1] is None


def test_with_cell_is_pure() -> None:
    cells = [Cell(is_const=True, value=1)]
    out = with_cell(cells, 0, Cell(is_const=True, value=9))
    assert cells[0].value == 1
    assert out[0].value == 9

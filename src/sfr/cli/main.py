"""Typer CLI: ``sfr info`` and ``sfr bench``."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import typer
from rich.console import Console
from rich.table import Table

from sfr.runner import run
from sfr.types import DataSpec

app = typer.Typer(add_completion=False, help="Spreadsheet formula-repair agent bench.")
console = Console()


@app.command()
def info() -> None:
    spec = DataSpec()
    console.print(f"[bold]Tasks:[/bold] {spec.n_tasks}  Cells/sheet: {spec.n_cells}")
    console.print(f"Bugs/sheet: {spec.n_bugs}  Assertion fraction: {spec.assertion_frac}")


@app.command()
def bench(
    out_dir: Path = typer.Option(Path("runs/latest")),
    n_tasks: int = typer.Option(190),
    seed: int = typer.Option(11037),
) -> None:
    spec = DataSpec(n_tasks=n_tasks, seed=seed)
    summary = run(out_dir, spec)

    table = Table(title=f"Formula repair — {summary['n_buggy_cells']:,} buggy cells")
    for col in ("strategy", "success", "error-free", "silent-wrong", "regression", "iters/bug"):
        table.add_column(col)
    for r in cast("list[dict[str, Any]]", summary["results"]):
        table.add_row(
            r["strategy"],
            f"{r['repair_success']:.3f}",
            f"{r['error_free_rate']:.3f}",
            f"{r['silent_wrong_rate']:.3f}",
            f"{r['regression_rate']:.3f}",
            f"{r['avg_iterations']:.1f}",
        )
    console.print(table)


if __name__ == "__main__":
    app()

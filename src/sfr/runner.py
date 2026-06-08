"""Orchestration: generate tasks, run every repair strategy, score, chart."""

from __future__ import annotations

import json
from pathlib import Path

from sfr.data.engine import evaluate
from sfr.data.generate import Task, generate
from sfr.models.repair import repair
from sfr.types import DataSpec, Strategy, StrategyResult


def evaluate_strategy(strategy: Strategy, tasks: list[Task]) -> StrategyResult:
    correct = error_free = silent_wrong = n_bugs = 0
    iters = 0
    regressed_tasks = 0
    for task in tasks:
        work, used = repair(strategy, task)
        iters += used
        vals = evaluate(work)
        for idx in task.buggy_indices:
            n_bugs += 1
            v = vals[idx]
            true_v = task.true_values[idx]
            if v is not None:
                error_free += 1
                if v == true_v:
                    correct += 1
                else:
                    silent_wrong += 1
        # a regression is a non-buggy asserted cell that no longer matches the truth
        buggy = set(task.buggy_indices)
        if any(a not in buggy and vals[a] != task.true_values[a] for a in task.assertion_indices):
            regressed_tasks += 1

    n_tasks = len(tasks)
    return StrategyResult(
        strategy=strategy,
        repair_success=correct / n_bugs,
        error_free_rate=error_free / n_bugs,
        silent_wrong_rate=silent_wrong / n_bugs,
        regression_rate=regressed_tasks / n_tasks,
        avg_iterations=iters / n_bugs,
        n_buggy_cells=n_bugs,
    )


def run(out_dir: Path, spec: DataSpec) -> dict[str, object]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tasks = generate(spec)
    results = [evaluate_strategy(s, tasks) for s in Strategy]
    summary = {
        "spec": spec.model_dump(),
        "n_tasks": spec.n_tasks,
        "n_buggy_cells": results[0].n_buggy_cells,
        "results": [r.model_dump() for r in results],
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str))

    try:
        from sfr.viz.charts import render_all

        render_all(results, Path("results/figures"))
    except Exception as exc:
        summary["chart_error"] = str(exc)
        raise
    return summary

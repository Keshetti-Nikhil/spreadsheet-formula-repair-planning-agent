# spreadsheet-formula-repair-planning-agent

![python](https://img.shields.io/badge/python-3.11+-blue)
![tests](https://img.shields.io/badge/tests-13_passing-brightgreen)
![mypy](https://img.shields.io/badge/mypy-strict-blue)
![ruff](https://img.shields.io/badge/lint-ruff-purple)
![scale](https://img.shields.io/badge/tasks-190-orange)
![license](https://img.shields.io/badge/license-MIT-green)

An iterative formula-repair agent benchmark over a real (tiny) spreadsheet
engine. Across 190 tasks (34-cell sheets, 5 injected bugs each, 950 buggy cells
total) it compares four repair strategies that share the same candidate edits and
differ only in their **acceptance rule**: no-feedback, error-feedback,
test-driven, and test-driven with rollback. Deterministic, offline, ~2s.

## The challenge

The seductive failure of agentic code repair is that clearing the error looks like
fixing the bug. An agent that edits a `#REF!` formula until the cell stops
erroring has produced something that *runs*, and is usually still *wrong*. Worse,
a fix that satisfies the cell's own test can silently break a different cell
downstream. This bench measures both failure modes directly: the **silently-wrong
rate** (no error, wrong value) and the **regression rate** (a fix that broke a
previously-correct cell).

## Use case

Use it to reason about verification in repair agents: how much an error signal
buys you (little), how much a local test buys you (some), and why only a global,
regression-aware oracle produces trustworthy repairs.

## Headline result

190 tasks · 34 cells/sheet · 5 bugs/sheet · 950 buggy cells · 45% of formula cells asserted.

| Strategy | Repair success | Error-free | Silently wrong | Regression | Iters/bug |
|---|---|---|---|---|---|
| no_feedback | 0.097 | 0.560 | 0.463 | 0.795 | 1.0 |
| error_feedback | 0.251 | **1.000** | 0.749 | 0.695 | 5.3 |
| test_driven | 0.544 | 0.985 | 0.441 | 0.479 | 8.0 |
| test_driven_rollback | **0.689** | 1.000 | **0.311** | **0.047** | 24.3 |

- **Error-feedback clears 100% of errors and is wrong 75% of the time.** Removing
  the `#REF!` is not fixing the bug; it just hides it. This is the single most
  important number in the repo: error-free is not a correctness signal.
- **A local test oracle helps but is not enough**: test-driven repair doubles
  success (0.54) yet still regresses a different cell on 48% of tasks, because it
  checks the cell it is editing, not the sheet.
- **Only the global, rollback-guarded strategy is trustworthy**: it cuts silently
  wrong to 0.31 and regressions to 0.05, but pays 3-5x the iterations.
- **No-feedback is a disaster** (0.10 success, 0.80 regression): applying the
  first plausible edit without any check is worse than doing nothing on most cells.

## Architecture

```mermaid
flowchart LR
    B[Buggy cell] --> C[Single-edit candidates]
    C --> A{Acceptance rule}
    A -->|none| N[First candidate]
    A -->|error| E[First error-free]
    A -->|local test| T[First that passes its own test]
    A -->|global + rollback| G[Min total assertion failures, revert if worse]
    N & E & T & G --> M[Success / silently-wrong / regression]
```

## Chart gallery

| | | |
|---|---|---|
| ![](results/figures/chart_1.png) | ![](results/figures/chart_2.png) | ![](results/figures/chart_3.png) |
| ![](results/figures/chart_4.png) | ![](results/figures/chart_5.png) | ![](results/figures/chart_6.png) |

## Test pyramid

```
            /\        end-to-end + silent-wrong claim (test_runner)
           /  \
          /----\      candidates + strategies (test_repair)
         /      \
        /--------\    engine + generation (test_engine, test_data)
       /__________\   13 tests total
```

## Quickstart

```bash
make install
make test         # 13 tests
make bench-fast   # 40 tasks
make bench        # full 190-task / 950-bug run, ~2s
```

## What is in the repo

```
src/sfr/
  types.py             DataSpec, StrategyResult, Op/Strategy enums
  data/engine.py       deterministic DAG spreadsheet engine with error propagation
  data/generate.py     sheet + assertion generation, three single-edit bug kinds
  models/repair.py     candidate edits + the four acceptance rules
  runner.py            scores success / silently-wrong / regression
  viz/charts.py        six charts incl. error-free-vs-correct gap
  cli/main.py          `sfr info` and `sfr bench`
```

## References

1. Le Goues, C. et al. (2012). *GenProg: A Generic Method for Automatic Software Repair.* IEEE TSE.
2. Madaan, A. et al. (2023). *Self-Refine: Iterative Refinement with Self-Feedback.* NeurIPS.
3. Chen, X. et al. (2023). *Teaching Large Language Models to Self-Debug.* arXiv:2304.05128.
4. Qin, Y. et al. (2024). *The Plausibility Trap in Automated Program Repair.*
5. Just, R. et al. (2014). *Defects4J: A Database of Existing Faults.* ISSTA.

## License

MIT.

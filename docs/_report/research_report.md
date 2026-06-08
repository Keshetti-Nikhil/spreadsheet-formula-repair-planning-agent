---
title: "Formula Repair and the Plausibility Trap: A 950-Bug Bench"
subtitle: "Why an agent that clears every error is still wrong three times in four"
author: "Nikhil Keshetti"
date: "2024-11-18"
---

# 1. The premise (or: why this bench exists)

When a code-repair agent edits a broken formula until it stops throwing an error,
it has done something that feels like success: the cell no longer shows `#REF!`,
the sheet recalculates, the red goes away. The uncomfortable truth is that "no
longer errors" and "now correct" are different properties, and the gap between
them is where repair agents quietly fail. An agent optimising for the absence of
an error will happily replace a dangling reference with *some* valid cell, clearing
the error and producing a confidently wrong number.

This benchmark isolates that gap. It builds a real, if tiny, spreadsheet engine,
injects bugs into 190 sheets, and runs four repair strategies that are identical
except for one thing: what they accept as a fix. The result is a clean dissection
of how much each level of verification actually buys, from nothing (apply the
first plausible edit) through error-checking and local testing to global,
regression-aware verification. The headline is uncomfortable: the strategy that
clears 100% of errors is correct only 25% of the time.

# 2. The spreadsheet engine

Cells form a directed acyclic graph: a formula references only lower-indexed
cells, so one forward pass evaluates the sheet. Constants hold integers; formulas
apply an operator (add, subtract, multiply, integer-divide, or identity) to their
referenced cells. Errors are first-class: a dangling reference or a divide-by-zero
produces an error state that propagates to every dependent cell, exactly as a real
spreadsheet shows `#REF!` cascading downstream. `test_engine.py` pins this
behaviour, including error propagation and the purity of cell edits.

# 3. Tasks and bugs

Each task is a 34-cell sheet generated deterministically with about a third
constants and the rest formulas, all error-free by construction. A random 45% of
the formula cells are designated assertions: their true values are the tests the
agent may consult. Five formula cells per sheet are then corrupted with one of
three single-edit bugs: a wrong reference (usually no error, just a wrong value),
a wrong operator (never errors, always wrong), or a dangling reference (a `#REF!`
error). Each bug is reversible by a single edit, so the true fix is always among
the candidates, the difficulty is entirely in *recognising* it.

# 4. The four strategies

All four generate the same candidate edits for a buggy cell, ordered minimal-edit
first (operator swaps, then reference replacements). They differ only in the
acceptance rule.

**No-feedback** applies the first candidate. **Error-feedback** applies the first
candidate that leaves the cell non-erroring. **Test-driven** applies the first
candidate that is error-free and, if the cell itself is asserted, matches its
expected value, a local oracle. **Test-driven with rollback** evaluates every
candidate against all assertions, picks the one minimising total assertion
failures, and reverts the cell entirely if even the best candidate would leave the
sheet worse than before, a global, regression-aware oracle.

# 5. Headline result, in detail

| Strategy | Success | Error-free | Silently wrong | Regression | Iters/bug |
|---|---|---|---|---|---|
| no_feedback | 0.097 | 0.560 | 0.463 | 0.795 | 1.0 |
| error_feedback | 0.251 | 1.000 | 0.749 | 0.695 | 5.3 |
| test_driven | 0.544 | 0.985 | 0.441 | 0.479 | 8.0 |
| test_driven_rollback | 0.689 | 1.000 | 0.311 | 0.047 | 24.3 |

The rendered results:

![Repair success](../../results/figures/chart_1.png){width=49%}
![Error-free vs correct](../../results/figures/chart_2.png){width=49%}

![Silently-wrong rate](../../results/figures/chart_3.png){width=49%}
![Regression rate](../../results/figures/chart_4.png){width=49%}

![Iterations per bug](../../results/figures/chart_5.png){width=49%}
![Correctness vs the silent-wrong trap](../../results/figures/chart_6.png){width=49%}

The error-free-versus-correct chart is the one to internalise: error-feedback's two
bars are 1.00 and 0.25, a gulf that is entirely silently-wrong repairs.

# 6. Why clearing the error is not fixing the bug

Two of the three bug kinds, wrong reference and wrong operator, do not error at
all; they just compute the wrong number. For those, "leaves the cell non-erroring"
is satisfied by the very first candidate, which is almost never the true fix, so
error-feedback's silently-wrong rate climbs to 0.75. For the dangling-reference
bugs that do error, error-feedback stops at the first candidate that points the
reference anywhere valid, which clears `#REF!` while pointing at the wrong cell.
In every case the error signal is satisfied long before correctness is. The
mechanism is general: an error is a property of a single cell's execution, while
correctness is a property of the cell's value relative to intent, and only the
latter is what a user cares about. Optimising the former is optimising the wrong
objective, and the bench quantifies exactly how wrong: three times in four.

# 7. Why a local test is not enough either

Test-driven repair consults the cell's own assertion and so fixes the asserted
buggy cells correctly, doubling success to 0.54. But it still regresses a different
cell on 48% of tasks. The reason is that editing a buggy cell changes every cell
downstream of it, and a candidate that makes the edited cell's own value look fine
can push a downstream asserted cell off its correct value. A local oracle cannot
see that, because it never looks past the cell it is editing. This is the agentic
analogue of a unit test that passes while breaking an integration test: necessary,
not sufficient.

# 8. Why global verification works, and what it costs

The rollback strategy evaluates the whole sheet's assertions for every candidate
and refuses any edit that increases total failures. It cuts silently-wrong to 0.31
and regressions to 0.05, the only strategy that is safe on both axes. It pays for
that with 24 candidate evaluations per bug against error-feedback's 5, because
global verification means re-checking the entire assertion set for every candidate.
That cost is the real price of trustworthy repair, and the bench makes it explicit
rather than pretending verification is free. For an LLM agent where each
"evaluation" is a tool call, this is the difference between a cheap, plausible, and
wrong agent and an expensive, verified, and correct one.

# 9. Limitations

The engine is integer-valued and the bugs are single-edit, which makes the true
fix always reachable and keeps value-equality clean; real repair faces multi-edit
bugs and floating-point comparisons. The candidate ordering models a minimal-edit
bias rather than a learned policy, and a real LLM would propose semantically richer
candidates. But the central result, that acceptance criteria dominate candidate
generation and that error-freeness is not correctness, is a property of the
verification objective and transfers to any repair agent.

# 10. What this looks like with real tools

Scaled to real spreadsheets or codebases, the iteration-cost gap widens, because
global verification means running the whole test suite per candidate. The practical
pattern the bench endorses is to generate candidates cheaply, filter with fast
local checks, and reserve full global verification for the final acceptance,
keeping the rollback guarantee while amortising its cost. The one thing the bench
rules out is trusting an error signal as a proxy for correctness.

# 11. Reproducing

```bash
make install
make bench    # full 190-task run, writes runs/latest/summary.json + 6 charts
make test     # 13 tests
```

Every number in section 5 is from `runs/latest/summary.json` at the default seed
11037. CI runs ruff, mypy --strict, the tests, and a 40-task benchmark on every push.

# 12. Test suite and results

Thirteen tests run under pytest across four files. `test_engine.py` checks
constant and formula evaluation, divide-by-zero and dangling-reference errors with
propagation, and edit purity. `test_data.py` checks determinism, that the true
sheet is error-free, that injected bugs actually change a value, and that
assertions land on formula cells. `test_repair.py` checks that the true fix is
always among the candidates and that error-feedback clears all errors.
`test_runner.py` runs the pipeline end to end and asserts the central claim: the
test-driven strategy has a strictly lower silently-wrong rate than error-feedback.

```
============================= test session starts ==============================
platform darwin -- Python 3.14.3, pytest-9.0.3
collected 13 items

tests/test_data.py .....                                                 [ 38%]
tests/test_engine.py ....                                                [ 69%]
tests/test_repair.py ..                                                  [ 84%]
tests/test_runner.py ..                                                  [100%]

============================== 13 passed in 1.46s ==============================
```

`ruff` and `mypy --strict` run alongside in CI, and the fast benchmark runs on
every push so a regression in the engine or any strategy fails the build.

# 13. References

1. Le Goues, C. et al. (2012). *GenProg: A Generic Method for Automatic Software Repair.* IEEE TSE.
2. Qi, Z. et al. (2015). *An Analysis of Patch Plausibility and Correctness for Generate-and-Validate Repair.* ISSTA.
3. Madaan, A. et al. (2023). *Self-Refine: Iterative Refinement with Self-Feedback.* NeurIPS.
4. Chen, X. et al. (2023). *Teaching Large Language Models to Self-Debug.* arXiv:2304.05128.
5. Just, R. et al. (2014). *Defects4J: A Database of Existing Faults to Enable Controlled Testing.* ISSTA.
6. Smith, E. et al. (2015). *Is the Cure Worse than the Disease? Overfitting in Automated Program Repair.* ESEC/FSE.

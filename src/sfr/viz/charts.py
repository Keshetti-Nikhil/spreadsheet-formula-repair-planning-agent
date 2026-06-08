"""Six charts for the formula-repair bench. Palette 'Feedback Amber', unique here."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from cycler import cycler
from matplotlib.axes import Axes

from sfr.types import StrategyResult

_COLORS = ("#283618", "#606C38", "#BC6C25", "#DDA15E", "#6B705C", "#A3B18A")
_BG, _GRID, _ACCENT = "#FEFCF3", "#E5E0CC", "#BC6C25"


def _style() -> None:
    matplotlib.rcParams.update(
        {
            "figure.facecolor": _BG,
            "axes.facecolor": _BG,
            "savefig.facecolor": _BG,
            "axes.edgecolor": _GRID,
            "axes.grid": True,
            "grid.color": _GRID,
            "grid.alpha": 0.6,
            "axes.prop_cycle": cycler(color=list(_COLORS)),
            "font.size": 10,
            "axes.titlesize": 13,
        }
    )


def _barchart(
    ax: Axes,
    names: list[str],
    vals: list[float],
    title: str,
    ylabel: str,
    accent_max: bool = False,
) -> None:
    bars = ax.bar(names, vals, color=_COLORS[: len(names)])
    if accent_max:
        bars[int(np.argmax(vals))].set_color(_ACCENT)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names, rotation=18, ha="right")
    ax.set(ylabel=ylabel, title=title)


def render_all(results: list[StrategyResult], out: Path) -> None:
    _style()
    out.mkdir(parents=True, exist_ok=True)
    names = [r.strategy.value for r in results]
    x = np.arange(len(results))

    # 1. repair success
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    _barchart(
        ax, names, [r.repair_success for r in results], "Repair success (correct value)", "rate"
    )
    fig.tight_layout()
    fig.savefig(out / "chart_1.png", dpi=130)
    plt.close(fig)

    # 2. error-free vs correct (the gap is silent-wrong)
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    ax.bar(x - 0.2, [r.error_free_rate for r in results], 0.4, label="error-free", color=_COLORS[1])
    ax.bar(
        x + 0.2,
        [r.repair_success for r in results],
        0.4,
        label="actually correct",
        color=_COLORS[2],
    )
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=18, ha="right")
    ax.set(ylabel="rate", title="Error-free vs correct (gap = silently wrong)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "chart_2.png", dpi=130)
    plt.close(fig)

    # 3. silent-wrong rate (the trap)
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    _barchart(
        ax,
        names,
        [r.silent_wrong_rate for r in results],
        "Silently-wrong rate (no error, wrong value)",
        "rate",
        accent_max=True,
    )
    fig.tight_layout()
    fig.savefig(out / "chart_3.png", dpi=130)
    plt.close(fig)

    # 4. regression rate
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    _barchart(
        ax,
        names,
        [r.regression_rate for r in results],
        "Regression rate (broke a good assertion)",
        "rate",
        accent_max=True,
    )
    fig.tight_layout()
    fig.savefig(out / "chart_4.png", dpi=130)
    plt.close(fig)

    # 5. iterations (cost)
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    _barchart(
        ax,
        names,
        [r.avg_iterations for r in results],
        "Average candidate evaluations per bug",
        "iterations",
    )
    fig.tight_layout()
    fig.savefig(out / "chart_5.png", dpi=130)
    plt.close(fig)

    # 6. success vs silent-wrong scatter
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    for i, r in enumerate(results):
        ax.scatter(r.silent_wrong_rate, r.repair_success, s=180, color=_COLORS[i])
        ax.annotate(r.strategy.value, (r.silent_wrong_rate, r.repair_success), fontsize=8)
    ax.set(
        xlabel="silently-wrong rate",
        ylabel="repair success",
        title="Correctness vs the silent-wrong trap",
    )
    fig.tight_layout()
    fig.savefig(out / "chart_6.png", dpi=130)
    plt.close(fig)

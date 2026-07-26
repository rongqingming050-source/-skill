"""Grouped bars with optional uncertainty and grayscale-safe hatching."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from ._style import COLOR_CYCLE, HATCHES, axis_label, figure_size, save_figure, style_axes
except ImportError:
    from _style import COLOR_CYCLE, HATCHES, axis_label, figure_size, save_figure, style_axes


def plot_grouped_bar(
    categories: Sequence[str],
    series: Mapping[str, Sequence[float]],
    *,
    y_label: str,
    y_unit: str | None = None,
    errors: Mapping[str, Sequence[float]] | None = None,
    error_definition: str | None = None,
    value_labels: bool = False,
    baseline: float | None = None,
    title: str | None = None,
    size_profile: str = "single",
    legend_location: str = "best",
    grayscale_safe: bool = False,
    output_path: str | Path | None = None,
):
    if not categories or not series:
        raise ValueError("categories and series must not be empty")
    x = np.arange(len(categories), dtype=float)
    width = min(0.22, 0.8 / len(series))
    fig, ax = plt.subplots(figsize=figure_size(size_profile))

    for index, (label, values) in enumerate(series.items()):
        y = np.asarray(values)
        if y.shape != x.shape:
            raise ValueError(f"Series {label!r} does not match categories")
        offset = (index - (len(series) - 1) / 2) * width
        yerr = None if errors is None or label not in errors else np.asarray(errors[label])
        bars = ax.bar(
            x + offset,
            y,
            width=width,
            label=label,
            color=COLOR_CYCLE[index % len(COLOR_CYCLE)],
            edgecolor="#9AA6B2",
            linewidth=0.6,
            hatch=HATCHES[index % len(HATCHES)] if grayscale_safe else None,
            yerr=yerr,
            error_kw={"elinewidth": 1.0, "capsize": 3, "capthick": 1.0},
        )
        if value_labels:
            ax.bar_label(bars, fmt="%.3g", padding=2, fontsize=7.5)

    if baseline is not None:
        ax.axhline(baseline, color="#7F8A95", linestyle="--", linewidth=0.9, label="基准")
    ax.set_xticks(x, categories)
    ax.set_ylabel(axis_label(y_label, y_unit))
    # Formal paper figures keep titles in the LaTeX caption.
    style_axes(ax, grid="y")
    ax.legend(frameon=False, loc=legend_location)
    if errors is not None and error_definition:
        ax.text(0.0, -0.20, f"误差棒：{error_definition}", transform=ax.transAxes, fontsize=7.5)
    fig.tight_layout()
    save_figure(fig, output_path)
    return fig, ax

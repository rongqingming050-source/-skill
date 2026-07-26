"""Box-and-point distribution plot with explicit group data."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from ._style import COLOR_CYCLE, axis_label, figure_size, save_figure, style_axes
except ImportError:
    from _style import COLOR_CYCLE, axis_label, figure_size, save_figure, style_axes


def plot_box_distribution(
    groups: Mapping[str, Sequence[float]],
    *,
    y_label: str,
    y_unit: str | None = None,
    show_points: bool = True,
    whisker_rule: float | tuple[float, float] = 1.5,
    title: str | None = None,
    size_profile: str = "single",
    output_path: str | Path | None = None,
):
    if not groups:
        raise ValueError("groups must not be empty")
    labels = list(groups)
    values = [np.asarray(groups[label], dtype=float) for label in labels]
    if any(item.ndim != 1 or item.size == 0 for item in values):
        raise ValueError("each group must contain a non-empty one-dimensional sequence")

    fig, ax = plt.subplots(figsize=figure_size(size_profile))
    box = ax.boxplot(
        values,
        tick_labels=labels,
        whis=whisker_rule,
        widths=0.55,
        patch_artist=True,
        medianprops={"color": "#46515C", "linewidth": 1.2},
        whiskerprops={"linewidth": 0.9},
        capprops={"linewidth": 0.9},
        boxprops={"linewidth": 0.9},
        flierprops={"marker": "o", "markersize": 3.5, "alpha": 0.5},
    )
    for index, patch in enumerate(box["boxes"]):
        patch.set_facecolor(COLOR_CYCLE[index % len(COLOR_CYCLE)])
        patch.set_alpha(0.35)

    if show_points:
        for index, group_values in enumerate(values, start=1):
            offsets = np.linspace(-0.12, 0.12, group_values.size) if group_values.size > 1 else np.array([0.0])
            ax.scatter(
                index + offsets,
                group_values,
                s=14,
                alpha=0.55,
                color=COLOR_CYCLE[(index - 1) % len(COLOR_CYCLE)],
                edgecolors="white",
                linewidths=0.4,
                zorder=3,
            )

    ax.set_ylabel(axis_label(y_label, y_unit))
    # Formal paper figures keep titles in the LaTeX caption.
    style_axes(ax, grid="y")
    fig.tight_layout()
    save_figure(fig, output_path)
    return fig, ax

"""Layout shell for evidence-ordered multi-panel figures."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from ._style import figure_size, save_figure, style_axes
except ImportError:
    from _style import figure_size, save_figure, style_axes


def plot_multi_panel(
    panel_drawers: Sequence[Callable],
    *,
    nrows: int,
    ncols: int,
    panel_titles: Sequence[str] | None = None,
    panel_labels: Sequence[str] | None = None,
    sharex: bool = False,
    sharey: bool = False,
    shared_legend: bool = True,
    title: str | None = None,
    size_profile: str = "double_four_panel",
    output_path: str | Path | None = None,
):
    """Each drawer receives one Axes and renders only its supplied real data."""
    if len(panel_drawers) > nrows * ncols or not panel_drawers:
        raise ValueError("panel count must fit the requested layout")
    if panel_titles and len(panel_titles) != len(panel_drawers):
        raise ValueError("panel_titles must match panel_drawers")
    labels = panel_labels or [f"({chr(97 + index)})" for index in range(len(panel_drawers))]
    if len(labels) != len(panel_drawers):
        raise ValueError("panel_labels must match panel_drawers")

    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=figure_size(size_profile),
        sharex=sharex,
        sharey=sharey,
        squeeze=False,
    )
    flat_axes = axes.ravel()
    for index, drawer in enumerate(panel_drawers):
        ax = flat_axes[index]
        drawer(ax)
        style_axes(ax, grid="y")
        title_text = panel_titles[index] if panel_titles else ""
        ax.set_title(f"{labels[index]} {title_text}".strip(), loc="left", fontsize=9, fontweight="bold")
    for ax in flat_axes[len(panel_drawers) :]:
        ax.set_visible(False)

    if shared_legend:
        handles, legend_labels = [], []
        for ax in flat_axes[: len(panel_drawers)]:
            for handle, label in zip(*ax.get_legend_handles_labels()):
                if label and label not in legend_labels:
                    handles.append(handle)
                    legend_labels.append(label)
            legend = ax.get_legend()
            if legend:
                legend.remove()
        if legend_labels:
            fig.legend(handles, legend_labels, loc="upper center", ncol=min(4, len(legend_labels)), frameon=False)

    # Panel labels remain as navigation aids; the overall title belongs in
    # the LaTeX caption.
    fig.subplots_adjust(wspace=0.28, hspace=0.32)
    save_figure(fig, output_path)
    return fig, axes

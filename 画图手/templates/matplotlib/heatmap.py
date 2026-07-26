"""Sequential or zero-centered heatmap with explicit labels and colorbar."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from ._style import axis_label, figure_size, save_figure, style_axes
except ImportError:
    from _style import axis_label, figure_size, save_figure, style_axes


def plot_heatmap(
    matrix: Sequence[Sequence[float]],
    row_labels: Sequence[str],
    column_labels: Sequence[str],
    *,
    x_label: str,
    y_label: str,
    value_label: str,
    x_unit: str | None = None,
    y_unit: str | None = None,
    scale: str = "sequential",
    vmin: float | None = None,
    vmax: float | None = None,
    annotate: bool = False,
    number_format: str = ".2g",
    title: str | None = None,
    size_profile: str = "single",
    output_path: str | Path | None = None,
):
    values = np.asarray(matrix, dtype=float)
    if values.ndim != 2 or values.shape != (len(row_labels), len(column_labels)):
        raise ValueError("matrix dimensions must match row_labels and column_labels")

    if scale not in {"sequential", "diverging"}:
        raise ValueError("scale must be 'sequential' or 'diverging'")
    if scale == "diverging" and (vmin is None or vmax is None):
        finite = np.abs(values[np.isfinite(values)])
        bound = float(finite.max()) if finite.size else 1.0
        vmin, vmax = -bound, bound

    cmap = plt.get_cmap("PuBu" if scale == "sequential" else "RdBu_r").with_extremes(bad="#EEF1F4")
    fig, ax = plt.subplots(figsize=figure_size(size_profile))
    image = ax.imshow(values, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto", interpolation="nearest")
    ax.set_xticks(np.arange(len(column_labels)), column_labels)
    ax.set_yticks(np.arange(len(row_labels)), row_labels)
    ax.set_xlabel(axis_label(x_label, x_unit))
    ax.set_ylabel(axis_label(y_label, y_unit))
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")

    colorbar = fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    colorbar.set_label(value_label, fontsize=9)
    colorbar.ax.tick_params(labelsize=8)

    if annotate:
        low = vmin if vmin is not None else float(np.nanmin(values))
        high = vmax if vmax is not None else float(np.nanmax(values))
        midpoint = low + 0.55 * (high - low)
        for row in range(values.shape[0]):
            for column in range(values.shape[1]):
                value = values[row, column]
                if np.isfinite(value):
                    ax.text(
                        column,
                        row,
                        format(value, number_format),
                        ha="center",
                        va="center",
                        fontsize=7.5,
                        color="white" if value > midpoint or value < low + 0.15 * (high - low) else "#46515C",
                    )

    # Formal paper figures keep titles in the LaTeX caption.
    style_axes(ax, grid="none")
    fig.tight_layout()
    save_figure(fig, output_path)
    return fig, ax

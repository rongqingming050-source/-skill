"""Observed points, supplied model fit, and optional uncertainty interval."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from ._style import COLORS, axis_label, figure_size, save_figure, style_axes
except ImportError:
    from _style import COLORS, axis_label, figure_size, save_figure, style_axes


def plot_scatter_fit(
    x: Sequence[float],
    y: Sequence[float],
    *,
    x_label: str,
    y_label: str,
    x_unit: str | None = None,
    y_unit: str | None = None,
    fit_x: Sequence[float] | None = None,
    fit_y: Sequence[float] | None = None,
    interval_lower: Sequence[float] | None = None,
    interval_upper: Sequence[float] | None = None,
    interval_label: str | None = None,
    point_label: str = "观测值",
    fit_label: str = "模型拟合",
    annotations: Sequence[dict] | None = None,
    title: str | None = None,
    size_profile: str = "single",
    output_path: str | Path | None = None,
):
    """The caller supplies fitted values; this template does not estimate a model."""
    x_values, y_values = np.asarray(x), np.asarray(y)
    if x_values.shape != y_values.shape or x_values.ndim != 1:
        raise ValueError("x and y must be one-dimensional and have equal length")

    fig, ax = plt.subplots(figsize=figure_size(size_profile))
    ax.scatter(
        x_values,
        y_values,
        s=22,
        alpha=0.68,
        color=COLORS["observed"],
        edgecolors="white",
        linewidths=0.5,
        label=point_label,
        zorder=3,
    )

    if (fit_x is None) != (fit_y is None):
        raise ValueError("fit_x and fit_y must be supplied together")
    if fit_x is not None and fit_y is not None:
        fit_x_values, fit_y_values = np.asarray(fit_x), np.asarray(fit_y)
        if fit_x_values.shape != fit_y_values.shape:
            raise ValueError("fit_x and fit_y must have equal length")
        order = np.argsort(fit_x_values)
        fit_x_values, fit_y_values = fit_x_values[order], fit_y_values[order]
        ax.plot(fit_x_values, fit_y_values, color=COLORS["model"], linewidth=1.7, label=fit_label)

        if (interval_lower is None) != (interval_upper is None):
            raise ValueError("interval_lower and interval_upper must be supplied together")
        if interval_lower is not None and interval_upper is not None:
            lower, upper = np.asarray(interval_lower)[order], np.asarray(interval_upper)[order]
            if lower.shape != fit_x_values.shape or upper.shape != fit_x_values.shape:
                raise ValueError("interval bounds must match fit_x")
            ax.fill_between(
                fit_x_values,
                lower,
                upper,
                color=COLORS["model"],
                alpha=0.18,
                linewidth=0,
                label=interval_label,
            )

    for item in annotations or []:
        ax.annotate(
            str(item["text"]),
            (float(item["x"]), float(item["y"])),
            xytext=(4, 4),
            textcoords="offset points",
            fontsize=7.5,
        )

    ax.set_xlabel(axis_label(x_label, x_unit))
    ax.set_ylabel(axis_label(y_label, y_unit))
    # Formal paper figures keep titles in the LaTeX caption.
    style_axes(ax, grid="both")
    if fit_x is not None or point_label:
        ax.legend(frameon=False)
    fig.tight_layout()
    save_figure(fig, output_path)
    return fig, ax

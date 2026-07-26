"""Residual-versus-fitted plot with an optional Q-Q evidence panel."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from ._style import COLORS, axis_label, figure_size, save_figure, style_axes
except ImportError:
    from _style import COLORS, axis_label, figure_size, save_figure, style_axes


def plot_residual_diagnostics(
    fitted: Sequence[float],
    residuals: Sequence[float],
    *,
    fitted_label: str = "拟合值",
    residual_label: str = "残差",
    fitted_unit: str | None = None,
    residual_unit: str | None = None,
    smooth_x: Sequence[float] | None = None,
    smooth_y: Sequence[float] | None = None,
    theoretical_quantiles: Sequence[float] | None = None,
    observed_quantiles: Sequence[float] | None = None,
    qq_label: str = "标准化残差",
    threshold: float | None = None,
    title: str | None = None,
    output_path: str | Path | None = None,
):
    """Quantiles and smooth trend are supplied by the modeling workflow, not estimated here."""
    fitted_values, residual_values = np.asarray(fitted), np.asarray(residuals)
    if fitted_values.shape != residual_values.shape or fitted_values.ndim != 1:
        raise ValueError("fitted and residuals must be one-dimensional and have equal length")
    has_qq = theoretical_quantiles is not None or observed_quantiles is not None
    if has_qq and (theoretical_quantiles is None or observed_quantiles is None):
        raise ValueError("theoretical_quantiles and observed_quantiles must be supplied together")

    profile = "double" if has_qq else "single"
    fig, axes = plt.subplots(1, 2 if has_qq else 1, figsize=figure_size(profile))
    residual_ax = np.atleast_1d(axes)[0]
    residual_ax.scatter(
        fitted_values,
        residual_values,
        s=22,
        alpha=0.68,
        color=COLORS["observed"],
        edgecolors="white",
        linewidths=0.5,
    )
    residual_ax.axhline(0, color=COLORS["baseline"], linestyle="--", linewidth=0.9)
    if (smooth_x is None) != (smooth_y is None):
        raise ValueError("smooth_x and smooth_y must be supplied together")
    if smooth_x is not None and smooth_y is not None:
        residual_ax.plot(smooth_x, smooth_y, color=COLORS["model"], linewidth=1.5, label="趋势")
        residual_ax.legend(frameon=False)
    if threshold is not None:
        residual_ax.axhline(threshold, color=COLORS["highlight"], linestyle=":", linewidth=0.9)
        residual_ax.axhline(-threshold, color=COLORS["highlight"], linestyle=":", linewidth=0.9)
    residual_ax.set_xlabel(axis_label(fitted_label, fitted_unit))
    residual_ax.set_ylabel(axis_label(residual_label, residual_unit))
    if has_qq:
        residual_ax.set_title("(a) 残差—拟合值", loc="left")
    style_axes(residual_ax, grid="both")

    if has_qq:
        qq_ax = np.atleast_1d(axes)[1]
        theoretical, observed = np.asarray(theoretical_quantiles), np.asarray(observed_quantiles)
        if theoretical.shape != observed.shape:
            raise ValueError("Q-Q quantile arrays must have equal length")
        qq_ax.scatter(theoretical, observed, s=22, alpha=0.68, color=COLORS["observed"])
        low = float(min(np.min(theoretical), np.min(observed)))
        high = float(max(np.max(theoretical), np.max(observed)))
        qq_ax.plot([low, high], [low, high], color=COLORS["baseline"], linestyle="--", linewidth=0.9)
        qq_ax.set_xlabel("理论分位数")
        qq_ax.set_ylabel(qq_label)
        qq_ax.set_title("(b) Q-Q 图", loc="left")
        style_axes(qq_ax, grid="both")
        # The overall title belongs in the LaTeX caption.

    fig.tight_layout()
    save_figure(fig, output_path)
    return fig, axes

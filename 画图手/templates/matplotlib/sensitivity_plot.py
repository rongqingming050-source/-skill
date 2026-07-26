"""Sensitivity, parameter-scan, or convergence curves with supplied bands."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from ._style import COLOR_CYCLE, LINE_STYLES, MARKERS, axis_label, figure_size, save_figure, style_axes
except ImportError:
    from _style import COLOR_CYCLE, LINE_STYLES, MARKERS, axis_label, figure_size, save_figure, style_axes


def plot_sensitivity(
    parameter_values: Sequence[float],
    responses: Mapping[str, Sequence[float]],
    *,
    parameter_label: str,
    response_label: str,
    parameter_unit: str | None = None,
    response_unit: str | None = None,
    uncertainty: Mapping[str, Mapping[str, Sequence[float] | str]] | None = None,
    baseline_x: float | None = None,
    baseline_y: float | None = None,
    selected_points: Mapping[str, tuple[float, float]] | None = None,
    y_scale: str = "linear",
    curve_kind: str = "sensitivity",
    title: str | None = None,
    size_profile: str = "single",
    output_path: str | Path | None = None,
):
    """For convergence, pass iteration as x and set curve_kind='convergence'."""
    x = np.asarray(parameter_values)
    if x.ndim != 1 or not responses:
        raise ValueError("parameter_values must be one-dimensional and responses must not be empty")
    if curve_kind not in {"sensitivity", "parameter_scan", "convergence"}:
        raise ValueError("unsupported curve_kind")

    fig, ax = plt.subplots(figsize=figure_size(size_profile))
    for index, (label, values) in enumerate(responses.items()):
        y = np.asarray(values)
        if y.shape != x.shape:
            raise ValueError(f"Response {label!r} does not match parameter_values")
        color = COLOR_CYCLE[index % len(COLOR_CYCLE)]
        ax.plot(
            x,
            y,
            label=label,
            color=color,
            linestyle=LINE_STYLES[index % len(LINE_STYLES)],
            marker=MARKERS[index % len(MARKERS)],
            markevery=max(1, len(x) // 12),
        )
        if uncertainty and label in uncertainty:
            band = uncertainty[label]
            lower, upper = np.asarray(band["lower"]), np.asarray(band["upper"])
            if lower.shape != x.shape or upper.shape != x.shape:
                raise ValueError(f"Uncertainty for {label!r} does not match parameter_values")
            ax.fill_between(
                x,
                lower,
                upper,
                color=color,
                alpha=0.18,
                linewidth=0,
                label=str(band.get("label", "")) or None,
            )

    if baseline_x is not None:
        ax.axvline(baseline_x, color="#7F8A95", linestyle="--", linewidth=0.9, label="基准参数")
    if baseline_y is not None:
        ax.axhline(baseline_y, color="#7F8A95", linestyle=":", linewidth=0.9, label="基准响应")
    for label, point in (selected_points or {}).items():
        ax.scatter(*point, color="#E69F00", marker="D", s=28, zorder=5)
        ax.annotate(label, point, xytext=(4, 4), textcoords="offset points", fontsize=7.5)

    ax.set_xlabel(axis_label(parameter_label, parameter_unit))
    ax.set_ylabel(axis_label(response_label, response_unit))
    ax.set_yscale(y_scale)
    # Formal paper figures keep titles in the LaTeX caption.
    style_axes(ax, grid="both")
    ax.legend(frameon=False)
    fig.tight_layout()
    save_figure(fig, output_path)
    return fig, ax

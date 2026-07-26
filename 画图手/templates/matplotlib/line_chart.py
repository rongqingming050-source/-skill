"""Parameterized line chart; callers must provide real data."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from ._style import COLOR_CYCLE, LINE_STYLES, MARKERS, axis_label, figure_size, save_figure, style_axes
except ImportError:
    from _style import COLOR_CYCLE, LINE_STYLES, MARKERS, axis_label, figure_size, save_figure, style_axes


def plot_line_chart(
    x: Sequence[float],
    series: Mapping[str, Sequence[float]],
    *,
    x_label: str,
    y_label: str,
    x_unit: str | None = None,
    y_unit: str | None = None,
    bands: Mapping[str, Mapping[str, Sequence[float] | str]] | None = None,
    reference_lines: Sequence[Mapping[str, float | str]] | None = None,
    annotations: Sequence[Mapping[str, float | str]] | None = None,
    title: str | None = None,
    y_scale: str = "linear",
    size_profile: str = "single",
    legend_location: str = "best",
    output_path: str | Path | None = None,
):
    """Draw ordered trends; `bands` values require lower/upper and may include label."""
    x_values = np.asarray(x)
    if x_values.ndim != 1 or not series:
        raise ValueError("x must be one-dimensional and series must not be empty")

    fig, ax = plt.subplots(figsize=figure_size(size_profile))
    for index, (label, values) in enumerate(series.items()):
        y_values = np.asarray(values)
        if y_values.shape != x_values.shape:
            raise ValueError(f"Series {label!r} does not match x")
        color = COLOR_CYCLE[index % len(COLOR_CYCLE)]
        ax.plot(
            x_values,
            y_values,
            label=label,
            color=color,
            linestyle=LINE_STYLES[index % len(LINE_STYLES)],
            marker=MARKERS[index % len(MARKERS)] if len(x_values) <= 30 else None,
            markevery=max(1, len(x_values) // 12),
        )
        if bands and label in bands:
            band = bands[label]
            lower, upper = np.asarray(band["lower"]), np.asarray(band["upper"])
            if lower.shape != x_values.shape or upper.shape != x_values.shape:
                raise ValueError(f"Band for {label!r} does not match x")
            ax.fill_between(
                x_values,
                lower,
                upper,
                color=color,
                alpha=0.18,
                linewidth=0,
                label=str(band.get("label", "")) or None,
            )

    for item in reference_lines or []:
        orientation = str(item.get("orientation", "horizontal"))
        value = float(item["value"])
        kwargs = {
            "color": str(item.get("color", "#7F8A95")),
            "linestyle": str(item.get("linestyle", "--")),
            "linewidth": 0.9,
            "label": item.get("label"),
        }
        (ax.axhline if orientation == "horizontal" else ax.axvline)(value, **kwargs)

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
    ax.set_yscale(y_scale)
    # Formal paper figures keep titles in the LaTeX caption.
    style_axes(ax, grid="y")
    if len(series) > 1 or bands or reference_lines:
        ax.legend(loc=legend_location, frameon=False)
    fig.tight_layout()
    save_figure(fig, output_path)
    return fig, ax

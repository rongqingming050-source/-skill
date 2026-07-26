"""Two-dimensional spatial points, paths, regions, and annotations."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from ._style import COLORS, COLOR_CYCLE, LINE_STYLES, MARKERS, axis_label, figure_size, save_figure, style_axes
except ImportError:
    from _style import COLORS, COLOR_CYCLE, LINE_STYLES, MARKERS, axis_label, figure_size, save_figure, style_axes


def plot_spatial_result(
    *,
    point_layers: Sequence[dict] | None = None,
    line_layers: Sequence[dict] | None = None,
    polygon_layers: Sequence[dict] | None = None,
    annotations: Sequence[dict] | None = None,
    x_label: str,
    y_label: str,
    x_unit: str | None = None,
    y_unit: str | None = None,
    equal_aspect: bool = True,
    title: str | None = None,
    size_profile: str = "single",
    output_path: str | Path | None = None,
):
    if not point_layers and not line_layers and not polygon_layers:
        raise ValueError("at least one real spatial layer is required")
    fig, ax = plt.subplots(figsize=figure_size(size_profile))

    for index, layer in enumerate(polygon_layers or []):
        x, y = np.asarray(layer["x"]), np.asarray(layer["y"])
        ax.fill(
            x,
            y,
            facecolor=layer.get("facecolor", COLORS["background_data"] if index == 0 else COLOR_CYCLE[index % len(COLOR_CYCLE)]),
            edgecolor=layer.get("edgecolor", "#7F8A95"),
            alpha=float(layer.get("alpha", 0.16)),
            linewidth=float(layer.get("linewidth", 0.8)),
            label=layer.get("label"),
        )

    for index, layer in enumerate(line_layers or []):
        x, y = np.asarray(layer["x"]), np.asarray(layer["y"])
        if x.shape != y.shape:
            raise ValueError("line layer x and y must have equal length")
        ax.plot(
            x,
            y,
            label=layer.get("label"),
            color=layer.get("color", COLOR_CYCLE[index % len(COLOR_CYCLE)]),
            linestyle=layer.get("linestyle", LINE_STYLES[index % len(LINE_STYLES)]),
            linewidth=float(layer.get("linewidth", 1.5)),
        )

    for index, layer in enumerate(point_layers or []):
        x, y = np.asarray(layer["x"]), np.asarray(layer["y"])
        if x.shape != y.shape:
            raise ValueError("point layer x and y must have equal length")
        ax.scatter(
            x,
            y,
            label=layer.get("label"),
            color=layer.get("color", COLOR_CYCLE[index % len(COLOR_CYCLE)]),
            marker=layer.get("marker", MARKERS[index % len(MARKERS)]),
            s=float(layer.get("size", 24)),
            alpha=float(layer.get("alpha", 0.8)),
            edgecolors=layer.get("edgecolor", "white"),
            linewidths=float(layer.get("edgewidth", 0.5)),
            zorder=3,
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
    if equal_aspect:
        ax.set_aspect("equal", adjustable="datalim")
    # Formal paper figures keep titles in the LaTeX caption.
    style_axes(ax, grid="both")
    handles, labels = ax.get_legend_handles_labels()
    if any(labels):
        ax.legend(frameon=False)
    fig.tight_layout()
    save_figure(fig, output_path)
    return fig, ax

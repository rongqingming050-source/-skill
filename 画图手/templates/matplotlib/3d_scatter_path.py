"""Three-dimensional points and ordered paths with explicit real layers."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from ._style import COLOR_CYCLE, LINE_STYLES, MARKERS, VIEW_3D, axis_label, figure_size, save_figure, style_3d_axes
except ImportError:
    from _style import COLOR_CYCLE, LINE_STYLES, MARKERS, VIEW_3D, axis_label, figure_size, save_figure, style_3d_axes


def _xyz(layer: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    arrays = tuple(np.asarray(layer[key], dtype=float) for key in ("x", "y", "z"))
    if not (arrays[0].shape == arrays[1].shape == arrays[2].shape) or arrays[0].ndim != 1:
        raise ValueError("each layer requires equal-length one-dimensional x, y, and z")
    if arrays[0].size == 0:
        raise ValueError("spatial layers cannot be empty")
    return arrays


def _data_aspect(layers: Sequence[dict]) -> tuple[float, float, float]:
    values = [_xyz(layer) for layer in layers]
    ranges = np.array([
        np.ptp(np.concatenate([value[index] for value in values])) for index in range(3)
    ], dtype=float)
    positive = ranges[ranges > 0]
    floor = float(positive.min()) * 0.08 if positive.size else 1.0
    ranges = np.maximum(ranges, floor)
    return tuple((ranges / ranges.max()).tolist())


def plot_3d_scatter_path(
    *,
    point_layers: Sequence[dict] | None = None,
    path_layers: Sequence[dict] | None = None,
    annotations: Sequence[dict] | None = None,
    x_label: str,
    y_label: str,
    z_label: str,
    x_unit: str | None = None,
    y_unit: str | None = None,
    z_unit: str | None = None,
    preserve_spatial_aspect: bool = True,
    elev: float = VIEW_3D["path"][0],
    azim: float = VIEW_3D["path"][1],
    title: str | None = None,
    size_profile: str = "single_3d",
    output_path: str | Path | None = None,
):
    """Plot real 3D point/path layers and optionally save the figure.

    Each layer must supply equal-length one-dimensional ``x``, ``y`` and
    ``z`` arrays. The return value is ``(figure, 3d_axes)``. Invalid or empty
    layers raise ``ValueError``. ``elev``/``azim`` map from the unified
    ``view_3d.elevation_deg``/``azimuth_deg`` fields; ``output_path`` maps
    from ``output_format.path`` and creates missing parent directories.
    """
    layers = list(point_layers or []) + list(path_layers or [])
    if not layers:
        raise ValueError("at least one real point or path layer is required")

    fig = plt.figure(figsize=figure_size(size_profile))
    ax = fig.add_subplot(111, projection="3d")
    for index, layer in enumerate(point_layers or []):
        x, y, z = _xyz(layer)
        ax.scatter(
            x, y, z,
            label=layer.get("label"),
            color=layer.get("color", COLOR_CYCLE[index % len(COLOR_CYCLE)]),
            marker=layer.get("marker", MARKERS[index % len(MARKERS)]),
            s=float(layer.get("size", 22)),
            alpha=float(layer.get("alpha", 0.75)),
            edgecolors=layer.get("edgecolor", "white"),
            linewidths=float(layer.get("edgewidth", 0.5)),
            depthshade=False,
        )

    offset = len(point_layers or [])
    for index, layer in enumerate(path_layers or []):
        x, y, z = _xyz(layer)
        color = layer.get("color", COLOR_CYCLE[(index + offset) % len(COLOR_CYCLE)])
        ax.plot(
            x, y, z,
            label=layer.get("label"),
            color=color,
            linestyle=layer.get("linestyle", LINE_STYLES[index % len(LINE_STYLES)]),
            linewidth=float(layer.get("linewidth", 1.5)),
        )
        if layer.get("mark_endpoints", True):
            ax.scatter([x[0]], [y[0]], [z[0]], marker="o", s=28, color=color, edgecolors="white", linewidths=0.6, depthshade=False)
            ax.scatter([x[-1]], [y[-1]], [z[-1]], marker="X", s=34, color=color, edgecolors="white", linewidths=0.6, depthshade=False)

    for item in annotations or []:
        ax.text(float(item["x"]), float(item["y"]), float(item["z"]), str(item["text"]), fontsize=7.5)

    ax.set_xlabel(axis_label(x_label, x_unit), labelpad=5)
    ax.set_ylabel(axis_label(y_label, y_unit), labelpad=5)
    ax.set_zlabel(axis_label(z_label, z_unit), labelpad=5)
    if preserve_spatial_aspect:
        ax.set_box_aspect(_data_aspect(layers))
    else:
        ax.set_box_aspect((1.0, 1.0, 0.72))
    style_3d_axes(ax, elev=elev, azim=azim)
    # Formal paper figures keep titles in the LaTeX caption.
    handles, labels = ax.get_legend_handles_labels()
    if any(labels):
        ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    save_figure(fig, output_path, preserve_size=True)
    return fig, ax

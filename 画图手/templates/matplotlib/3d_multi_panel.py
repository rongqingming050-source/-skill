"""Three-dimensional spatial overview paired with xy/xz/yz projections."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
import importlib

import matplotlib.pyplot as plt
import numpy as np

try:
    from ._style import COLOR_CYCLE, LINE_STYLES, MARKERS, VIEW_3D, axis_label, figure_size, save_figure, style_3d_axes, style_axes, compact_legend_kwargs
except ImportError:
    from _style import COLOR_CYCLE, LINE_STYLES, MARKERS, VIEW_3D, axis_label, figure_size, save_figure, style_3d_axes, style_axes, compact_legend_kwargs

_path_module = importlib.import_module(f"{__package__}.3d_scatter_path" if __package__ else "3d_scatter_path")
_data_aspect, _xyz = _path_module._data_aspect, _path_module._xyz


def plot_3d_multi_panel(
    *,
    point_layers: Sequence[dict] | None = None,
    path_layers: Sequence[dict] | None = None,
    x_label: str,
    y_label: str,
    z_label: str,
    x_unit: str | None = None,
    y_unit: str | None = None,
    z_unit: str | None = None,
    projections: Sequence[str] = ("xy", "xz", "yz"),
    index_label: str = "路径索引",
    elev: float = VIEW_3D["path"][0],
    azim: float = VIEW_3D["path"][1],
    size_profile: str = "double_four_panel",
    output_path: str | Path | None = None,
):
    """Pair a real 3D point/path overview with one to three 2D panels.

    Supported projection names are ``xy``, ``xz``, ``yz`` and ``index_z``.
    ``index_z`` uses each layer's optional one-dimensional ``index`` array,
    otherwise its zero-based sample order. The return value is
    ``(figure, (3d_axes, *projection_axes))``. Empty layers, inconsistent
    indices and unsupported projections raise ``ValueError``. Unified spec
    view angles map to ``elev``/``azim`` and ``output_format.path`` maps to
    ``output_path``; missing parent directories are created.
    """
    layers = list(path_layers or []) + list(point_layers or [])
    if not layers:
        raise ValueError("at least one real point or path layer is required")
    allowed = {"xy", "xz", "yz", "index_z"}
    if not projections or not set(projections).issubset(allowed) or len(projections) > 3:
        raise ValueError("projections must contain one to three of: xy, xz, yz, index_z")

    fig = plt.figure(figsize=figure_size(size_profile))
    if len(projections) == 1:
        grid = fig.add_gridspec(1, 2, left=0.06, right=0.98, bottom=0.12, top=0.88, wspace=0.24, width_ratios=(1.22, 1.0))
        ax3d = fig.add_subplot(grid[0, 0], projection="3d")
        axes2d = [fig.add_subplot(grid[0, 1])]
    elif len(projections) == 2:
        grid = fig.add_gridspec(2, 2, left=0.045, right=0.985, bottom=0.095, top=0.89, wspace=0.58, hspace=0.34, width_ratios=(1.12, 1.0))
        ax3d = fig.add_subplot(grid[:, 0], projection="3d")
        axes2d = [fig.add_subplot(grid[0, 1]), fig.add_subplot(grid[1, 1])]
    else:
        grid = fig.add_gridspec(2, 2, left=0.055, right=0.98, bottom=0.095, top=0.89, wspace=0.26, hspace=0.32)
        ax3d = fig.add_subplot(grid[0, 0], projection="3d")
        axes2d = [fig.add_subplot(grid[index // 2, index % 2]) for index in range(1, 4)]

    layer_styles: list[tuple[str, str, str]] = []
    for index, layer in enumerate(path_layers or []):
        color = layer.get("color", COLOR_CYCLE[index % len(COLOR_CYCLE)])
        linestyle = layer.get("linestyle", LINE_STYLES[index % len(LINE_STYLES)])
        x, y, z = _xyz(layer)
        ax3d.plot(x, y, z, label=layer.get("label"), color=color, linestyle=linestyle, linewidth=float(layer.get("linewidth", 1.5)))
        layer_styles.append(("path", color, linestyle))
    path_count = len(path_layers or [])
    for index, layer in enumerate(point_layers or []):
        color = layer.get("color", COLOR_CYCLE[index % len(COLOR_CYCLE)])
        marker = layer.get("marker", MARKERS[index % len(MARKERS)])
        x, y, z = _xyz(layer)
        ax3d.scatter(x, y, z, label=layer.get("label"), color=color, marker=marker, s=float(layer.get("size", 22)), alpha=float(layer.get("alpha", 0.75)), depthshade=False)
        layer_styles.append(("point", color, marker))

    all_coordinates = [_xyz(layer) for layer in layers]

    def padded_limits(values) -> tuple[float, float]:
        low, high = float(np.nanmin(values)), float(np.nanmax(values))
        span = high - low
        pad = 0.05 * span if span > 0 else 0.5
        return low - pad, high + pad

    coordinate_limits = {
        key: padded_limits(np.concatenate([value[position] for value in all_coordinates]))
        for position, key in enumerate(("x", "y", "z"))
    }
    ax3d.set_xlim(coordinate_limits["x"])
    ax3d.set_ylim(coordinate_limits["y"])
    ax3d.set_zlim(coordinate_limits["z"])

    axis_data = {"x": (x_label, x_unit), "y": (y_label, y_unit), "z": (z_label, z_unit)}
    panel_letters = "bcde"
    for panel_index, (ax, projection) in enumerate(zip(axes2d, projections)):
        for index, layer in enumerate(layers):
            x, y, z = _xyz(layer)
            coordinates = {"x": x, "y": y, "z": z}
            kind, color, pattern = layer_styles[index]
            if projection == "index_z":
                sequence = np.asarray(layer.get("index", np.arange(z.size)), dtype=float)
                if sequence.ndim != 1 or sequence.shape != z.shape:
                    raise ValueError("each index_z layer requires an index array matching x, y, and z")
                horizontal, vertical = sequence, z
            else:
                first, second = projection
                horizontal, vertical = coordinates[first], coordinates[second]
            if kind == "point":
                ax.scatter(horizontal, vertical, label=layer.get("label"), color=color, marker=pattern, s=float(layer.get("size", 22)), alpha=float(layer.get("alpha", 0.75)), edgecolors=layer.get("edgecolor", "white"), linewidths=float(layer.get("edgewidth", 0.5)), zorder=3)
            else:
                ax.plot(horizontal, vertical, label=layer.get("label"), color=color, linestyle=pattern, linewidth=float(layer.get("linewidth", 1.5)))
        if projection == "index_z":
            all_indices = [np.asarray(layer.get("index", np.arange(_xyz(layer)[2].size)), dtype=float) for layer in layers]
            ax.set_xlim(padded_limits(np.concatenate(all_indices)))
            ax.set_ylim(coordinate_limits["z"])
            ax.set_xlabel(index_label)
            ax.set_ylabel(axis_label(z_label, z_unit))
            title = "高度—路径索引"
        else:
            first, second = projection
            ax.set_xlim(coordinate_limits[first])
            ax.set_ylim(coordinate_limits[second])
            ax.set_xlabel(axis_label(*axis_data[first]))
            ax.set_ylabel(axis_label(*axis_data[second]))
            title = projection.upper() + " 投影"
        style_axes(ax, grid="both")
        ax.set_title(f"({panel_letters[panel_index]}) {title}", loc="left", fontsize=9, fontweight="bold")

    ax3d.set_xlabel(axis_label(x_label, x_unit), labelpad=4)
    ax3d.set_ylabel(axis_label(y_label, y_unit), labelpad=4)
    ax3d.set_zlabel(axis_label(z_label, z_unit), labelpad=4)
    ax3d.set_box_aspect(_data_aspect(layers))
    style_3d_axes(ax3d, elev=elev, azim=azim)
    ax3d.tick_params(labelsize=7.5, pad=1)
    ax3d.set_title("(a) 三维总体", loc="left", fontsize=9, fontweight="bold")
    handles, labels = ax3d.get_legend_handles_labels()
    if any(labels):
        fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.54, 0.972), **compact_legend_kwargs(columns=min(4, len(labels))))
    save_figure(fig, output_path, preserve_size=True)
    return fig, (ax3d, *axes2d)

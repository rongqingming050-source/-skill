"""Evidence pair: one 3D response surface and its precise 2D contour."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize
import importlib

try:
    from ._style import COLORS, VIEW_3D, axis_label, figure_size, save_figure, style_3d_axes
except ImportError:
    from _style import COLORS, VIEW_3D, axis_label, figure_size, save_figure, style_3d_axes

_surface_module = importlib.import_module(f"{__package__}.3d_surface" if __package__ else "3d_surface")
_surface_grid = _surface_module._surface_grid


def plot_contour_with_surface(
    x,
    y,
    z,
    *,
    x_label: str,
    y_label: str,
    z_label: str,
    x_unit: str | None = None,
    y_unit: str | None = None,
    z_unit: str | None = None,
    levels: int | Sequence[float] = 12,
    highlights: Sequence[dict] | None = None,
    cmap: str = "PuBu",
    color_limits: tuple[float, float] | None = None,
    elev: float = VIEW_3D["surface"][0],
    azim: float = VIEW_3D["surface"][1],
    panel_titles: tuple[str, str] = ("三维总体形态", "二维等高线"),
    size_profile: str = "double_3d",
    output_path: str | Path | None = None,
):
    """Plot a grid as a 3D surface and 2D contour with one color domain.

    ``x``/``y`` may be one-dimensional coordinates with ``z`` shaped as
    ``(len(y), len(x))``, or all three may be matching two-dimensional grids.
    The return value is ``(figure, (3d_axes, contour_axes), contour_set)``.
    Shape and color-limit errors raise ``ValueError``. The unified spec maps
    ``contour_levels`` to ``levels``, view angles to ``elev``/``azim``, and
    ``output_format.path`` to ``output_path``; missing parents are created.
    """
    x_grid, y_grid, z_grid = _surface_grid(x, y, z)
    if color_limits is None:
        vmin, vmax = float(np.nanmin(z_grid)), float(np.nanmax(z_grid))
    else:
        vmin, vmax = map(float, color_limits)
    if not vmin < vmax:
        raise ValueError("color_limits must satisfy vmin < vmax")
    norm = Normalize(vmin=vmin, vmax=vmax)

    fig = plt.figure(figsize=figure_size(size_profile))
    grid = fig.add_gridspec(
        1,
        3,
        left=0.055,
        right=0.94,
        bottom=0.125,
        top=0.88,
        width_ratios=(1.0, 1.12, 0.045),
        wspace=0.28,
    )
    ax3d = fig.add_subplot(grid[0, 0], projection="3d")
    ax2d = fig.add_subplot(grid[0, 1])
    colorbar_axes = fig.add_subplot(grid[0, 2])
    surface = ax3d.plot_surface(x_grid, y_grid, z_grid, cmap=cmap, norm=norm, linewidth=0, shade=False, alpha=0.90)
    contour = ax2d.contourf(x_grid, y_grid, z_grid, levels=levels, cmap=cmap, norm=norm)
    ax2d.contour(x_grid, y_grid, z_grid, levels=levels, colors="#7F8A95", linewidths=0.45, alpha=0.55)

    for item in highlights or []:
        xh, yh, zh = float(item["x"]), float(item["y"]), float(item["z"])
        label = item.get("label")
        ax3d.scatter([xh], [yh], [zh], color=item.get("color", COLORS["highlight"]), s=32, edgecolors="white", linewidths=0.7, depthshade=False)
        ax2d.scatter([xh], [yh], color=item.get("color", COLORS["highlight"]), s=28, edgecolors="white", linewidths=0.7, zorder=4)
        if label:
            ax2d.annotate(
                str(label),
                (xh, yh),
                xytext=(16, 12),
                textcoords="offset points",
                fontsize=7.5,
                arrowprops={"arrowstyle": "-", "color": COLORS["baseline"], "linewidth": 0.6},
            )

    ax3d.set_xlabel(axis_label(x_label, x_unit), labelpad=2)
    ax3d.set_ylabel(axis_label(y_label, y_unit), labelpad=2)
    ax3d.set_zlabel(axis_label(z_label, z_unit), labelpad=2)
    # Axes3D may omit or clip its rotated z label at some azimuths/backends.
    # Keep the semantic label on zaxis, hide that unstable artist, and place
    # one deterministic overlay inside the reserved left margin.
    ax3d.zaxis.label.set_visible(False)
    ax3d.text2D(
        0.01,
        0.50,
        axis_label(z_label, z_unit),
        transform=ax3d.transAxes,
        rotation=90,
        ha="center",
        va="center",
        fontsize=8,
    )
    ax3d.set_box_aspect((1.0, 1.0, 0.72))
    style_3d_axes(ax3d, elev=elev, azim=azim)
    ax3d.tick_params(labelsize=7.5, pad=1)
    ax2d.set_xlabel(axis_label(x_label, x_unit))
    ax2d.set_ylabel(axis_label(y_label, y_unit))
    ax2d.set_aspect("auto")
    ax3d.set_title(f"(a) {panel_titles[0]}", loc="left", fontsize=9, fontweight="bold")
    ax2d.set_title(f"(b) {panel_titles[1]}", loc="left", fontsize=9, fontweight="bold")
    colorbar = fig.colorbar(surface, cax=colorbar_axes)
    colorbar.set_label("")
    colorbar.ax.set_title(axis_label(z_label, z_unit), fontsize=8, pad=4)
    colorbar.ax.tick_params(labelsize=8, width=0.7)
    save_figure(fig, output_path, preserve_size=True)
    return fig, (ax3d, ax2d), contour

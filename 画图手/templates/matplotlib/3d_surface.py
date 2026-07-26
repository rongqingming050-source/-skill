"""Parameterized response surface for a real z=f(x, y) grid."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize

try:
    from ._style import COLORS, VIEW_3D, axis_label, figure_size, save_figure, style_3d_axes
except ImportError:
    from _style import COLORS, VIEW_3D, axis_label, figure_size, save_figure, style_3d_axes


def _surface_grid(x, y, z) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x_arr, y_arr, z_arr = np.asarray(x), np.asarray(y), np.asarray(z)
    if x_arr.ndim == y_arr.ndim == 1:
        if z_arr.shape != (y_arr.size, x_arr.size):
            raise ValueError("z must have shape (len(y), len(x)) for one-dimensional x and y")
        x_arr, y_arr = np.meshgrid(x_arr, y_arr)
    elif x_arr.shape != y_arr.shape or x_arr.shape != z_arr.shape or x_arr.ndim != 2:
        raise ValueError("x, y, and z must be matching two-dimensional grids")
    if not np.isfinite(z_arr).any():
        raise ValueError("z must contain at least one finite real value")
    return x_arr, y_arr, z_arr


def plot_3d_surface(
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
    colorbar_label: str | None = None,
    cmap: str = "PuBu",
    color_limits: tuple[float, float] | None = None,
    highlights: Sequence[dict] | None = None,
    elev: float = VIEW_3D["surface"][0],
    azim: float = VIEW_3D["surface"][1],
    surface_alpha: float = 0.90,
    show_mesh: bool = False,
    title: str | None = None,
    size_profile: str = "single_3d",
    output_path: str | Path | None = None,
):
    """Draw only supplied grid data; highlights require real x/y/z coordinates."""
    x_grid, y_grid, z_grid = _surface_grid(x, y, z)
    if color_limits is None:
        vmin, vmax = float(np.nanmin(z_grid)), float(np.nanmax(z_grid))
    else:
        vmin, vmax = map(float, color_limits)
    if not vmin < vmax:
        raise ValueError("color_limits must satisfy vmin < vmax")

    fig = plt.figure(figsize=figure_size(size_profile))
    ax = fig.add_subplot(111, projection="3d")
    surface = ax.plot_surface(
        x_grid,
        y_grid,
        z_grid,
        cmap=cmap,
        norm=Normalize(vmin=vmin, vmax=vmax),
        alpha=surface_alpha,
        linewidth=0.35 if show_mesh else 0.0,
        edgecolor="#666666" if show_mesh else "none",
        antialiased=True,
        shade=False,
    )

    for item in highlights or []:
        ax.scatter(
            [float(item["x"])],
            [float(item["y"])],
            [float(item["z"])],
            s=float(item.get("size", 32)),
            marker=item.get("marker", "o"),
            color=item.get("color", COLORS["highlight"]),
            edgecolors="white",
            linewidths=0.7,
            depthshade=False,
            label=item.get("label"),
        )

    ax.set_xlabel(axis_label(x_label, x_unit), labelpad=5)
    ax.set_ylabel(axis_label(y_label, y_unit), labelpad=5)
    ax.set_zlabel(axis_label(z_label, z_unit), labelpad=5)
    ax.set_box_aspect((1.0, 1.0, 0.72))
    style_3d_axes(ax, elev=elev, azim=azim)
    # Formal paper figures keep titles in the LaTeX caption.
    if highlights and any(item.get("label") for item in highlights):
        ax.legend(frameon=False, loc="upper left")
    colorbar = fig.colorbar(surface, ax=ax, shrink=0.72, pad=0.08, aspect=22)
    colorbar.set_label(colorbar_label or axis_label(z_label, z_unit), fontsize=8)
    colorbar.ax.tick_params(labelsize=8, width=0.7)
    fig.tight_layout()
    save_figure(fig, output_path, preserve_size=True)
    return fig, ax

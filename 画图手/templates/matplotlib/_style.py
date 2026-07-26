"""Shared publication style for mathematical-modeling paper figures.

The default palette uses a low-saturation blue as the visual anchor, a small
amount of restrained orange for emphasis, and cool gray for context data.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import matplotlib.pyplot as plt
from matplotlib.transforms import Bbox


COLORS = {
    "primary": "#4C78A8",
    "primary_light": "#86A6C5",
    "accent": "#D98C5F",
    "background_data": "#AEB8C2",
    "baseline": "#7F8A95",
    "grid": "#DCE2E8",
    "ink": "#46515C",
    "panel": "#FBFCFD",
    # Backward-compatible semantic aliases.
    "observed": "#4C78A8",
    "model": "#D98C5F",
    "alternative": "#86A6C5",
    "highlight": "#D98C5F",
    "category_5": "#B7C8D8",
    "category_6": "#C4CDD5",
}
FORCE_COLOR_SEMANTICS = {
    "external_force": COLORS["ink"],
    "force_component": COLORS["highlight"],
    "auxiliary_projection": COLORS["highlight"],
    "coordinate_motion": COLORS["observed"],
}
COLOR_CYCLE = [
    COLORS["primary"],
    COLORS["primary_light"],
    COLORS["background_data"],
    COLORS["accent"],
    COLORS["category_5"],
    COLORS["category_6"],
]
LINE_STYLES = ["-", "--", "-.", ":"]
MARKERS = ["o", "s", "^", "D", "v", "P"]
# Hatching is opt-in for grayscale printing, not part of the default color
# workflow.  ``None`` means no texture.
HATCHES = [None, None, None, "//", None, None]
SIZE_PROFILES = {
    "single": (3.45, 2.35),
    "single_two_panel": (3.45, 3.05),
    "double": (7.0, 4.1),
    "double_four_panel": (7.0, 5.3),
    "single_3d": (3.45, 2.85),
    "double_3d": (7.0, 4.8),
}
VIEW_3D = {
    "surface": (28.0, -135.0),
    "path": (24.0, -60.0),
}


def apply_style() -> None:
    """Apply the defaults defined in docs/08_visual_style_spec.md."""
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": [
                "Source Han Sans SC",
                "Noto Sans CJK SC",
                "Microsoft YaHei",
                "SimHei",
                "Arial",
                "DejaVu Sans",
            ],
            "mathtext.fontset": "stix",
            "axes.unicode_minus": False,
            "axes.titlesize": 10.5,
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 8,
            "axes.linewidth": 0.7,
            "axes.edgecolor": COLORS["baseline"],
            "axes.labelcolor": COLORS["ink"],
            "xtick.color": COLORS["ink"],
            "ytick.color": COLORS["ink"],
            "lines.linewidth": 1.5,
            "lines.markersize": 4.5,
            "grid.color": COLORS["grid"],
            "grid.linewidth": 0.45,
            "grid.alpha": 0.85,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.04,
            "figure.dpi": 120,
            "savefig.dpi": 300,
        }
    )


def figure_size(profile: str = "single") -> tuple[float, float]:
    if profile not in SIZE_PROFILES:
        raise ValueError(f"Unknown size profile: {profile}")
    return SIZE_PROFILES[profile]


def axis_label(name: str, unit: str | None = None) -> str:
    if unit is not None and str(unit).strip().lower() in {"", "1", "none", "dimensionless", "无", "无量纲"}:
        unit = None
    return f"{name} ({unit})" if unit else name


def compact_legend_kwargs(*, columns: int = 3) -> dict:
    """Return a compact legend style for fixed-size paper figures."""
    return {
        "ncol": columns,
        "frameon": False,
        "fontsize": 7.5,
        "handlelength": 1.6,
        "handletextpad": 0.45,
        "columnspacing": 0.9,
        "borderaxespad": 0.2,
        "labelspacing": 0.35,
    }


def offset_for_index(index: int, radius: float = 7.0) -> tuple[float, float]:
    """Stable label offsets in points for nearby annotations."""
    offsets = (
        (radius, radius),
        (-1.35 * radius, radius),
        (radius, -1.25 * radius),
        (-1.35 * radius, -1.25 * radius),
        (1.8 * radius, 0.0),
        (-1.8 * radius, 0.0),
    )
    return offsets[index % len(offsets)]


def leader_line_style(overrides: dict | None = None, *, color: str | None = None) -> dict:
    """Return a thin leader-line style for offset labels."""
    style = {
        "color": color or COLORS["baseline"],
        "linewidth": 0.55,
        "linestyle": "-",
        "alpha": 0.78,
    }
    if overrides:
        style.update(overrides)
    return style


def annotation_arrowprops(style: dict | None = None, *, color: str | None = None) -> dict:
    """Convert leader-line style to Matplotlib annotation arrowprops."""
    line_style = leader_line_style(style, color=color)
    return {
        "arrowstyle": "-",
        "color": line_style["color"],
        "linewidth": line_style["linewidth"],
        "linestyle": line_style["linestyle"],
        "alpha": line_style["alpha"],
        "shrinkA": 0,
        "shrinkB": 0,
    }


def _renderer(fig):
    fig.canvas.draw()
    return fig.canvas.get_renderer()


def layout_artists(fig):
    """Return visible layout-relevant text and legend artists."""
    artists = []
    for ax in fig.axes:
        is_3d = hasattr(ax, "get_zlim3d")
        candidates = [ax.title, ax.xaxis.label, ax.yaxis.label]
        if not is_3d:
            candidates.extend(ax.texts)
        if hasattr(ax, "zaxis"):
            candidates.append(ax.zaxis.label)
        for item in candidates:
            if item.get_visible() and item.get_text().strip():
                artists.append(item)
    artists.extend(legend for legend in fig.legends if legend.get_visible())
    return artists


def artists_outside_figure(fig, *, pad_px: float = 2.0) -> list[str]:
    """List layout artists whose bounding boxes leave the fixed canvas."""
    renderer = _renderer(fig)
    canvas = Bbox.from_extents(
        fig.bbox.x0 + pad_px,
        fig.bbox.y0 + pad_px,
        fig.bbox.x1 - pad_px,
        fig.bbox.y1 - pad_px,
    )
    outside = []
    for artist in layout_artists(fig):
        bbox = artist.get_window_extent(renderer)
        if bbox.width <= 0 or bbox.height <= 0:
            continue
        if not canvas.contains(bbox.x0, bbox.y0) or not canvas.contains(bbox.x1, bbox.y1):
            label = getattr(artist, "get_text", lambda: artist.__class__.__name__)()
            outside.append(str(label) or artist.__class__.__name__)
    return outside


def overlapping_label_pairs(fig, *, min_area_px: float = 36.0) -> list[tuple[str, str]]:
    """Find obvious overlaps among explicit annotation labels, not tick labels."""
    renderer = _renderer(fig)
    labels = []
    for ax in fig.axes:
        if hasattr(ax, "get_zlim3d"):
            continue
        for text in ax.texts:
            if text.get_visible() and text.get_text().strip():
                labels.append((text.get_text(), text.get_window_extent(renderer)))
    pairs: list[tuple[str, str]] = []
    for left_index, (left_label, left_bbox) in enumerate(labels):
        for right_label, right_bbox in labels[left_index + 1:]:
            overlap = Bbox.intersection(left_bbox, right_bbox)
            if overlap is not None and overlap.width * overlap.height >= min_area_px:
                pairs.append((str(left_label), str(right_label)))
    return pairs


def style_axes(ax, *, grid: Literal["none", "x", "y", "both"] = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(COLORS["baseline"])
    ax.spines["bottom"].set_color(COLORS["baseline"])
    ax.spines["left"].set_linewidth(0.65)
    ax.spines["bottom"].set_linewidth(0.65)
    ax.set_facecolor(COLORS["panel"])
    ax.set_axisbelow(True)
    if grid != "none":
        ax.grid(True, axis=grid, color=COLORS["grid"], linewidth=0.45, alpha=0.85)


def style_3d_axes(ax, *, elev: float, azim: float, grid: bool = True) -> None:
    """Apply the low-decoration 3D defaults from docs/08_visual_style_spec.md."""
    ax.view_init(elev=elev, azim=azim)
    ax.grid(grid)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor((0.98, 0.99, 1.0, 0.0))
        axis.pane.set_edgecolor(COLORS["grid"])
        axis._axinfo["grid"].update(color=(0.82, 0.85, 0.88, 0.70), linewidth=0.45)


def save_figure(
    fig,
    output_path: str | Path | None,
    *,
    dpi: int = 300,
    preserve_size: bool = False,
) -> None:
    """Save to a caller path, creating parents and optionally keeping figsize."""
    if output_path is None:
        return
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    kwargs = {}
    if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        kwargs["dpi"] = dpi
    if preserve_size:
        # The global tight-bbox default is useful for ad-hoc charts but changes
        # PDF/SVG page dimensions. Override it for fixed paper size profiles.
        with plt.rc_context({"savefig.bbox": None}):
            fig.savefig(path, bbox_inches=None, **kwargs)
    else:
        fig.savefig(path, bbox_inches="tight", pad_inches=0.04, **kwargs)


def save_figure_bundle(
    fig,
    output_base: str | Path,
    *,
    dpi: int = 300,
    preserve_size: bool = False,
) -> list[Path]:
    """Save the formal PDF first, then a raster preview with the same layout."""
    base = Path(output_base)
    if base.suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        base = base.with_suffix("")
    paths = [base.with_suffix(".pdf"), base.with_suffix(".png")]
    save_figure(fig, paths[0], preserve_size=preserve_size)
    save_figure(fig, paths[1], dpi=dpi, preserve_size=preserve_size)
    return paths


apply_style()

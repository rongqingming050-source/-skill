"""Basic 3D geometry overview with orthogonal projections.

The template draws supplied geometry only. Plane vertices, vector starts,
directions, rays, points and intersections must be computed upstream.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, Polygon
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

try:
    from ._style import (
        COLORS,
        VIEW_3D,
        annotation_arrowprops,
        axis_label,
        figure_size,
        leader_line_style as resolve_leader_line_style,
        offset_for_index,
        save_figure,
        style_3d_axes,
        style_axes,
    )
except ImportError:
    from _style import (
        COLORS,
        VIEW_3D,
        annotation_arrowprops,
        axis_label,
        figure_size,
        leader_line_style as resolve_leader_line_style,
        offset_for_index,
        save_figure,
        style_3d_axes,
        style_axes,
    )


VALID_PROJECTIONS = ("xy", "xz", "yz")
PROJECTION_SCORE_WEIGHTS = {
    "vector_length_score": 0.28,
    "point_separation_score": 0.18,
    "plane_area_score": 0.22,
    "nondegenerate_ratio": 0.20,
    "additional_relation_score": 0.12,
}
DEFAULT_MIN_PROJECTION_INFORMATION = 0.08
DEGENERATE_LENGTH_RATIO = 0.035
DEGENERATE_AREA_RATIO = 0.003
DEFAULT_LABEL_CONFIG = {
    "use_leader_line": True,
    "label_offset": "auto",
    "label_anchor": "auto",
    "leader_line_style": {
        "color": COLORS["baseline"],
        "linewidth": 0.55,
        "linestyle": "-",
        "alpha": 0.78,
    },
}


def _as_vector3(value, *, field: str) -> np.ndarray:
    array = np.asarray(value, dtype=float)
    if array.shape != (3,) or not np.isfinite(array).all():
        raise ValueError(f"{field} must be a finite three-element coordinate")
    return array


def _vertices(item: dict, *, field: str) -> np.ndarray:
    array = np.asarray(item.get("vertices"), dtype=float)
    if array.ndim != 2 or array.shape[1] != 3 or array.shape[0] < 3 or not np.isfinite(array).all():
        raise ValueError(f"{field}.vertices must be an Nx3 finite polygon with at least three points")
    return array


def _point(item: dict, *, field: str) -> np.ndarray:
    if "coordinate" in item:
        return _as_vector3(item["coordinate"], field=f"{field}.coordinate")
    if all(key in item for key in ("x", "y", "z")):
        return _as_vector3([item["x"], item["y"], item["z"]], field=field)
    raise ValueError(f"{field} requires coordinate or x/y/z")


def _segment_start_end(item: dict, *, field: str, ray: bool = False) -> tuple[np.ndarray, np.ndarray]:
    start_key = "origin" if ray else "start"
    vector_key = "direction" if ray else "vector"
    if start_key not in item or vector_key not in item:
        raise ValueError(f"{field} requires {start_key} and {vector_key}")
    start = _as_vector3(item[start_key], field=f"{field}.{start_key}")
    vector = _as_vector3(item[vector_key], field=f"{field}.{vector_key}")
    if np.linalg.norm(vector) <= 0:
        raise ValueError(f"{field}.{vector_key} must be non-zero")
    scale = float(item.get("length", 1.0))
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError(f"{field}.length must be a positive finite value")
    end = start + scale * vector
    return start, end


def _collect_points(
    planes: Sequence[dict],
    vectors: Sequence[dict],
    rays: Sequence[dict],
    points: Sequence[dict],
    intersections: Sequence[dict],
) -> np.ndarray:
    coordinates: list[np.ndarray] = []
    for index, plane in enumerate(planes):
        coordinates.append(_vertices(plane, field=f"planes[{index}]"))
    for index, vector in enumerate(vectors):
        start, end = _segment_start_end(vector, field=f"vectors[{index}]")
        coordinates.append(np.vstack([start, end]))
    for index, ray in enumerate(rays):
        start, end = _segment_start_end(ray, field=f"rays[{index}]", ray=True)
        coordinates.append(np.vstack([start, end]))
    for index, point in enumerate(points):
        coordinates.append(_point(point, field=f"points[{index}]")[None, :])
    for index, point in enumerate(intersections):
        coordinates.append(_point(point, field=f"intersections[{index}]")[None, :])
    if not coordinates:
        raise ValueError("at least one geometry object is required")
    return np.vstack(coordinates)


def _limits(values: np.ndarray) -> dict[str, tuple[float, float]]:
    result: dict[str, tuple[float, float]] = {}
    for position, key in enumerate(("x", "y", "z")):
        low, high = float(np.nanmin(values[:, position])), float(np.nanmax(values[:, position]))
        span = high - low
        pad = 0.06 * span if span > 0 else 0.5
        result[key] = (low - pad, high + pad)
    return result


def _data_aspect(limits: dict[str, tuple[float, float]]) -> tuple[float, float, float]:
    ranges = np.array([limits[key][1] - limits[key][0] for key in ("x", "y", "z")], dtype=float)
    positive = ranges[ranges > 0]
    floor = float(positive.min()) * 0.08 if positive.size else 1.0
    ranges = np.maximum(ranges, floor)
    return tuple((ranges / ranges.max()).tolist())


def _project(values: np.ndarray, projection: str) -> tuple[np.ndarray, np.ndarray]:
    if projection == "xy":
        return values[:, 0], values[:, 1]
    if projection == "xz":
        return values[:, 0], values[:, 2]
    if projection == "yz":
        return values[:, 1], values[:, 2]
    raise ValueError("projections must contain one to three of: xy, xz, yz")


def _polygon_area_2d(x_values: np.ndarray, y_values: np.ndarray) -> float:
    if x_values.size < 3:
        return 0.0
    return float(0.5 * abs(np.dot(x_values, np.roll(y_values, -1)) - np.dot(y_values, np.roll(x_values, -1))))


def _validate_projection_list(projections: Sequence[str], *, field: str) -> list[str]:
    result = list(projections)
    if not result or len(result) > 3 or not set(result).issubset(set(VALID_PROJECTIONS)):
        raise ValueError(f"{field} must contain one to three of: xy, xz, yz")
    return result


def _projection_ranges(limits: dict[str, tuple[float, float]], projection: str) -> tuple[float, float]:
    first, second = projection
    return limits[first][1] - limits[first][0], limits[second][1] - limits[second][0]


def _span(limits: dict[str, tuple[float, float]], axis: str) -> float:
    return max(float(limits[axis][1] - limits[axis][0]), 1e-12)


def _normalized_projected_points(values: np.ndarray, limits: dict[str, tuple[float, float]], projection: str) -> np.ndarray:
    first, second = projection
    x_values, y_values = _project(values, projection)
    return np.column_stack(
        [
            (x_values - limits[first][0]) / _span(limits, first),
            (y_values - limits[second][0]) / _span(limits, second),
        ]
    )


def _projection_diagonal(limits: dict[str, tuple[float, float]], projection: str) -> float:
    width, height = _projection_ranges(limits, projection)
    return max(float(np.hypot(width, height)), 1e-12)


def _projection_area_scale(limits: dict[str, tuple[float, float]], projection: str) -> float:
    width, height = _projection_ranges(limits, projection)
    return max(float(width * height), 1e-12)


def _projected_segment_length(start: np.ndarray, end: np.ndarray, projection: str) -> float:
    projected = np.vstack([start, end])
    x_values, y_values = _project(projected, projection)
    return float(np.hypot(x_values[1] - x_values[0], y_values[1] - y_values[0]))


def _normalized_projected_segment_length(
    start: np.ndarray,
    end: np.ndarray,
    limits: dict[str, tuple[float, float]],
    projection: str,
) -> float:
    values = _normalized_projected_points(np.vstack([start, end]), limits, projection)
    return min(float(np.hypot(*(values[1] - values[0])) / np.sqrt(2.0)), 1.0)


def _normalized_polygon_area(vertices: np.ndarray, limits: dict[str, tuple[float, float]], projection: str) -> float:
    values = _normalized_projected_points(vertices, limits, projection)
    return min(_polygon_area_2d(values[:, 0], values[:, 1]), 1.0)


def _max_normalized_point_separation(points: list[np.ndarray], limits: dict[str, tuple[float, float]], projection: str) -> float:
    if len(points) < 2:
        return 0.0
    values = _normalized_projected_points(np.vstack(points), limits, projection)
    max_distance = 0.0
    for left in range(len(values)):
        for right in range(left + 1, len(values)):
            distance = float(np.hypot(*(values[right] - values[left])) / np.sqrt(2.0))
            max_distance = max(max_distance, distance)
    return min(max_distance, 1.0)


def _validate_projection_threshold(value: float) -> float:
    threshold = float(value)
    if not np.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
        raise ValueError("min_projection_information must be between 0 and 1")
    return threshold


def _raw_projection_components(
    projection: str,
    *,
    planes: Sequence[dict],
    vectors: Sequence[dict],
    rays: Sequence[dict],
    points: Sequence[dict],
    intersections: Sequence[dict],
    limits: dict[str, tuple[float, float]],
) -> dict:
    segment_ratios: list[float] = []
    degenerate_objects: list[dict] = []
    total_objects = 0
    nondegenerate_objects = 0

    for index, vector in enumerate(vectors):
        start, end = _segment_start_end(vector, field=f"vectors[{index}]")
        ratio = _normalized_projected_segment_length(start, end, limits, projection)
        segment_ratios.append(ratio)
        total_objects += 1
        if ratio <= DEGENERATE_LENGTH_RATIO:
            degenerate_objects.append({
                "projection": projection,
                "object_type": "vector",
                "object_index": index,
                "label": vector.get("label", f"v{index + 1}"),
                "reason": "projected length is near zero",
            })
        else:
            nondegenerate_objects += 1

    for index, ray in enumerate(rays):
        start, end = _segment_start_end(ray, field=f"rays[{index}]", ray=True)
        ratio = _normalized_projected_segment_length(start, end, limits, projection)
        segment_ratios.append(ratio)
        total_objects += 1
        if ratio <= DEGENERATE_LENGTH_RATIO:
            degenerate_objects.append({
                "projection": projection,
                "object_type": "ray",
                "object_index": index,
                "label": ray.get("label", f"r{index + 1}"),
                "reason": "projected length is near zero",
            })
        else:
            nondegenerate_objects += 1

    plane_areas: list[float] = []
    for index, plane in enumerate(planes):
        vertices = _vertices(plane, field=f"planes[{index}]")
        area = _normalized_polygon_area(vertices, limits, projection)
        plane_areas.append(area)
        total_objects += 1
        if area <= DEGENERATE_AREA_RATIO:
            degenerate_objects.append({
                "projection": projection,
                "object_type": "plane",
                "object_index": index,
                "label": plane.get("label", f"P{index + 1}"),
                "reason": "projected area is near zero; draw as line segment",
            })
        else:
            nondegenerate_objects += 1

    labeled_points = [_point(point, field=f"points[{index}]") for index, point in enumerate(points)]
    labeled_points.extend(_point(point, field=f"intersections[{index}]") for index, point in enumerate(intersections))
    point_separation = _max_normalized_point_separation(labeled_points, limits, projection)
    if len(labeled_points) >= 2:
        total_objects += 1
        if point_separation <= DEGENERATE_LENGTH_RATIO:
            degenerate_objects.append({
                "projection": projection,
                "object_type": "point_cluster",
                "object_index": None,
                "label": "points/intersections",
                "reason": "points and intersections have weak projected separation",
            })
        else:
            nondegenerate_objects += 1

    return {
        "vector_length_score": min(float(np.mean(segment_ratios)) if segment_ratios else 0.0, 1.0),
        "point_separation_score": point_separation,
        "plane_area_score": min(float(np.mean(plane_areas)) if plane_areas else 0.0, 1.0),
        "nondegenerate_ratio": (nondegenerate_objects / total_objects) if total_objects else 0.0,
        "additional_relation_score": 0.0,
        "degenerate_objects": degenerate_objects,
    }


def _score_projection_candidates(
    candidates: Sequence[str],
    *,
    planes: Sequence[dict],
    vectors: Sequence[dict],
    rays: Sequence[dict],
    points: Sequence[dict],
    intersections: Sequence[dict],
    limits: dict[str, tuple[float, float]],
) -> dict[str, dict]:
    raw = {
        projection: _raw_projection_components(
            projection,
            planes=planes,
            vectors=vectors,
            rays=rays,
            points=points,
            intersections=intersections,
            limits=limits,
        )
        for projection in candidates
    }
    relation_keys = ("vector_length_score", "point_separation_score", "plane_area_score")
    for projection in candidates:
        wins = 0
        possible = 0
        for key in relation_keys:
            values = {candidate: raw[candidate][key] for candidate in candidates}
            best = max(values.values())
            if best > DEGENERATE_LENGTH_RATIO:
                possible += 1
                if np.isclose(values[projection], best, rtol=0, atol=1e-9):
                    wins += 1
        raw[projection]["additional_relation_score"] = wins / possible if possible else 0.0

    scored: dict[str, dict] = {}
    for projection, components in raw.items():
        score_components = {
            key: round(float(components[key]), 4)
            for key in PROJECTION_SCORE_WEIGHTS
        }
        score = sum(PROJECTION_SCORE_WEIGHTS[key] * float(components[key]) for key in PROJECTION_SCORE_WEIGHTS)
        scored[projection] = {
            "score": round(min(max(float(score), 0.0), 1.0), 4),
            "score_components": score_components,
            "degenerate_objects": components["degenerate_objects"],
        }
    return scored


def _skip_reason(projection: str, info: dict, *, selected: Sequence[str], threshold: float, mode: str) -> list[str]:
    reasons: list[str] = []
    if projection not in selected:
        if mode == "auto" and info["score"] < threshold:
            reasons.append("score below min_projection_information")
        elif mode == "auto":
            reasons.append("not among the highest-information one or two projections")
        else:
            reasons.append("not requested by force_projections")
    for item in info["degenerate_objects"]:
        reasons.append(f"{item['object_type']} {item['label']}: {item['reason']}")
    return reasons


def _select_projections(
    *,
    projections: Sequence[str] | None,
    projection_mode: str,
    force_projections: Sequence[str] | None,
    min_projection_information: float,
    planes: Sequence[dict],
    vectors: Sequence[dict],
    rays: Sequence[dict],
    points: Sequence[dict],
    intersections: Sequence[dict],
    limits: dict[str, tuple[float, float]],
) -> tuple[list[str], dict]:
    threshold = _validate_projection_threshold(min_projection_information)
    candidates = _validate_projection_list(projections or VALID_PROJECTIONS, field="projections")
    mode = projection_mode.lower()
    if force_projections is not None:
        forced = _validate_projection_list(force_projections, field="force_projections")
        candidates = list(dict.fromkeys([*candidates, *forced]))
        selected = forced
        mode = "force"
    elif mode in {"force", "forced", "manual"}:
        selected = candidates
        forced = candidates
        mode = "force"
    elif mode == "auto":
        forced = []
        scored_for_ranking = _score_projection_candidates(
            candidates,
            planes=planes,
            vectors=vectors,
            rays=rays,
            points=points,
            intersections=intersections,
            limits=limits,
        )
        ranked = sorted(candidates, key=lambda projection: scored_for_ranking[projection]["score"], reverse=True)
        selected = [projection for projection in ranked if scored_for_ranking[projection]["score"] >= threshold][:2]
        if not selected:
            selected = [ranked[0]]
    else:
        raise ValueError("projection_mode must be 'auto' or 'force'")

    scored = _score_projection_candidates(
        candidates,
        planes=planes,
        vectors=vectors,
        rays=rays,
        points=points,
        intersections=intersections,
        limits=limits,
    )
    skipped = [projection for projection in candidates if projection not in selected]
    skip_reasons = {
        projection: _skip_reason(projection, scored[projection], selected=selected, threshold=threshold, mode=mode)
        for projection in candidates
        if projection not in selected or scored[projection]["degenerate_objects"]
    }
    degenerate_objects = [
        item
        for projection in candidates
        for item in scored[projection]["degenerate_objects"]
    ]
    metadata = {
        "projection_mode": mode,
        "candidate_projections": candidates,
        "selected_projections": selected,
        "skipped_projections": skipped,
        "forced_projections": forced,
        "scores": {projection: scored[projection]["score"] for projection in candidates},
        "score_components": {projection: scored[projection]["score_components"] for projection in candidates},
        "threshold": threshold,
        "degenerate_objects": degenerate_objects,
        "skip_reasons": skip_reasons,
        # Backward-compatible aliases for earlier smoke reports.
        "mode": mode,
        "selected": selected,
        "skipped": [{"projection": projection, "reason": skip_reasons.get(projection, []), "score": scored[projection]["score"]} for projection in skipped],
        "candidate_information": [
            {"projection": projection, "score": scored[projection]["score"], **scored[projection]["score_components"]}
            for projection in candidates
        ],
        "forced_degenerate": [item for item in degenerate_objects if item["projection"] in selected],
        "min_projection_information": threshold,
    }
    return selected, metadata


def _projection_labels(
    projection: str,
    *,
    x_label: str,
    y_label: str,
    z_label: str,
    x_unit: str | None,
    y_unit: str | None,
    z_unit: str | None,
) -> tuple[str, str, str, str]:
    axis_data = {
        "x": (x_label, x_unit),
        "y": (y_label, y_unit),
        "z": (z_label, z_unit),
    }
    first, second = projection
    return first, second, axis_label(*axis_data[first]), axis_label(*axis_data[second])


def _build_label_config(
    label_defaults: dict | None,
    *,
    label_offset=None,
    label_anchor=None,
    use_leader_line: bool | None = None,
    leader_line_style: dict | None = None,
) -> dict:
    config = {
        "use_leader_line": DEFAULT_LABEL_CONFIG["use_leader_line"],
        "label_offset": DEFAULT_LABEL_CONFIG["label_offset"],
        "label_anchor": DEFAULT_LABEL_CONFIG["label_anchor"],
        "leader_line_style": dict(DEFAULT_LABEL_CONFIG["leader_line_style"]),
    }
    if label_defaults:
        for key in ("use_leader_line", "label_offset", "label_anchor"):
            if key in label_defaults and label_defaults[key] is not None:
                config[key] = label_defaults[key]
        if label_defaults.get("leader_line_style") is not None:
            config["leader_line_style"].update(label_defaults["leader_line_style"])
    if label_offset is not None:
        config["label_offset"] = label_offset
    if label_anchor is not None:
        config["label_anchor"] = label_anchor
    if use_leader_line is not None:
        config["use_leader_line"] = use_leader_line
    if leader_line_style is not None:
        config["leader_line_style"].update(leader_line_style)
    return config


def _resolve_label_config(item: dict | None, global_config: dict) -> dict:
    config = {
        "use_leader_line": global_config["use_leader_line"],
        "label_offset": global_config["label_offset"],
        "label_anchor": global_config["label_anchor"],
        "leader_line_style": dict(global_config["leader_line_style"]),
    }
    item = item or {}
    for key in ("use_leader_line", "label_offset", "label_anchor"):
        if key in item and item[key] is not None:
            config[key] = item[key]
    if item.get("leader_line_style") is not None:
        config["leader_line_style"].update(item["leader_line_style"])
    return config


def _label_offset_2d(config: dict, *, index: int) -> tuple[float, float]:
    raw = config.get("label_offset")
    if raw is None or raw == "auto":
        return offset_for_index(index, radius=7.0)
    values = tuple(float(value) for value in raw)
    if len(values) == 2:
        return values
    if len(values) == 3:
        return values[0], values[1]
    raise ValueError("label_offset for 2D projection labels must contain two values")


def _label_offset_3d(
    config: dict,
    *,
    index: int,
    limits: dict[str, tuple[float, float]],
) -> np.ndarray:
    raw = config.get("label_offset")
    ranges = np.array([limits[key][1] - limits[key][0] for key in ("x", "y", "z")], dtype=float)
    ranges = np.maximum(ranges, 1e-12)
    if raw is not None and raw != "auto":
        values = np.asarray(raw, dtype=float)
        if values.shape == (3,):
            return values
        if values.shape == (2,):
            return np.array([values[0] * ranges[0] * 0.004, values[1] * ranges[1] * 0.004, 0.0])
        raise ValueError("label_offset for 3D labels must contain two screen-offset values or three data-offset values")
    dx, dy = offset_for_index(index, radius=1.0)
    dz = (0.018 * ranges[2]) * ((index % 3) - 1)
    return np.array([0.035 * dx * ranges[0], 0.035 * dy * ranges[1], dz])


def _anchor_from_item(
    item: dict,
    default: np.ndarray,
    *,
    label_anchor=None,
    start: np.ndarray | None = None,
    end: np.ndarray | None = None,
    centroid: np.ndarray | None = None,
) -> np.ndarray:
    raw = item.get("label_anchor", label_anchor)
    if raw is None or raw == "auto":
        return default
    if isinstance(raw, str):
        key = raw.lower()
        if key in {"start", "tail"} and start is not None:
            return start
        if key in {"end", "head"} and end is not None:
            return end
        if key in {"mid", "middle", "center"} and start is not None and end is not None:
            return start + 0.5 * (end - start)
        if key in {"center", "point"}:
            return default
        if key in {"centroid", "inside"} and centroid is not None:
            return centroid
        raise ValueError(f"unsupported label_anchor value: {raw}")
    return _as_vector3(raw, field="label_anchor")


def _label_fraction_from_anchor(label_anchor, default: float) -> float:
    if not isinstance(label_anchor, str) or label_anchor == "auto":
        return default
    key = label_anchor.lower()
    if key in {"start", "tail"}:
        return 0.0
    if key in {"mid", "middle", "center"}:
        return 0.5
    if key in {"end", "head"}:
        return 1.0
    return default


def _annotate_2d(
    ax,
    x: float,
    y: float,
    label: str | None,
    *,
    offset: tuple[float, float] = (4, 4),
    color: str | None = None,
    use_leader_line: bool = False,
    leader_line_style: dict | None = None,
) -> None:
    if label:
        arrowprops = annotation_arrowprops(leader_line_style, color=color) if use_leader_line else None
        ax.annotate(
            str(label),
            (x, y),
            xytext=offset,
            textcoords="offset points",
            fontsize=7.5,
            color=color,
            arrowprops=arrowprops,
            zorder=7,
        )


def _label_3d(
    ax,
    anchor: np.ndarray,
    label: str | None,
    *,
    color: str,
    limits: dict[str, tuple[float, float]],
    index: int,
    label_config: dict,
) -> None:
    if not label:
        return
    offset = _label_offset_3d(label_config, index=index, limits=limits)
    text_position = anchor + offset
    if label_config["use_leader_line"] and np.linalg.norm(offset) > 0:
        style = resolve_leader_line_style(label_config.get("leader_line_style"), color=color)
        ax.plot(
            [anchor[0], text_position[0]],
            [anchor[1], text_position[1]],
            [anchor[2], text_position[2]],
            color=style["color"],
            linewidth=style["linewidth"],
            linestyle=style["linestyle"],
            alpha=style["alpha"],
            zorder=6,
        )
    ax.text(*text_position, str(label), fontsize=7.5, color=color, clip_on=True, zorder=7)


def _draw_arrow_2d(
    ax,
    start: np.ndarray,
    end: np.ndarray,
    projection: str,
    *,
    color: str,
    linestyle: str,
    label: str | None,
    label_fraction: float = 1.0,
    label_config: dict,
    label_index: int = 0,
    degenerate_note: str | None = None,
    degenerate_tolerance: float = 1e-12,
    is_degenerate: bool | None = None,
) -> None:
    projected = np.vstack([start, end])
    x_values, y_values = _project(projected, projection)
    arrow = FancyArrowPatch(
        (x_values[0], y_values[0]),
        (x_values[1], y_values[1]),
        arrowstyle="-|>",
        mutation_scale=9,
        linewidth=1.0,
        linestyle=linestyle,
        color=color,
        shrinkA=0,
        shrinkB=0,
        zorder=4,
    )
    ax.add_patch(arrow)
    label_point = projected[0] + _label_fraction_from_anchor(label_config.get("label_anchor"), label_fraction) * (projected[1] - projected[0])
    label_x, label_y = _project(label_point[None, :], projection)
    label_offset_2d = _label_offset_2d(label_config, index=label_index)
    if (is_degenerate if is_degenerate is not None else np.hypot(x_values[1] - x_values[0], y_values[1] - y_values[0]) <= degenerate_tolerance):
        arrow.set_visible(False)
        ax.scatter([x_values[0]], [y_values[0]], color=color, marker="o", s=18, zorder=4)
        _annotate_2d(
            ax,
            float(x_values[0]),
            float(y_values[0]),
            degenerate_note or (f"{label}⊥" if label else None),
            offset=label_offset_2d,
            color=color,
            use_leader_line=label_config["use_leader_line"],
            leader_line_style=label_config.get("leader_line_style"),
        )
    else:
        _annotate_2d(
            ax,
            float(label_x[0]),
            float(label_y[0]),
            label,
            offset=label_offset_2d,
            color=color,
            use_leader_line=label_config["use_leader_line"],
            leader_line_style=label_config.get("leader_line_style"),
        )


def plot_3d_geometry(
    planes: Sequence[dict] | None = None,
    vectors: Sequence[dict] | None = None,
    rays: Sequence[dict] | None = None,
    points: Sequence[dict] | None = None,
    intersections: Sequence[dict] | None = None,
    *,
    x_label: str = "x",
    y_label: str = "y",
    z_label: str = "z",
    x_unit: str | None = None,
    y_unit: str | None = None,
    z_unit: str | None = None,
    projections: Sequence[str] | None = None,
    projection_mode: str = "auto",
    min_projection_information: float = DEFAULT_MIN_PROJECTION_INFORMATION,
    force_projections: Sequence[str] | None = None,
    elev: float = VIEW_3D["path"][0],
    azim: float = VIEW_3D["path"][1],
    box_aspect: tuple[float, float, float] | str | None = None,
    size_profile: str = "double_3d",
    label_defaults: dict | None = None,
    label_offset=None,
    label_anchor=None,
    use_leader_line: bool | None = None,
    leader_line_style: dict | None = None,
    output_path: str | Path | None = None,
):
    """Draw supplied planes, vectors, rays, points and intersections.

    Planes require ``vertices`` as an ``Nx3`` polygon. Vectors require
    ``start`` and ``vector``; rays require ``origin`` and ``direction``.
    Points and intersections require ``coordinate`` or explicit ``x/y/z``.
    Supported projections are ``xy``, ``xz`` and ``yz``. By default,
    ``projection_mode="auto"`` selects the one or two projections with the
    most projected information; ``force_projections`` keeps requested panels
    even when a vector or plane degenerates. Label offset, anchor and leader
    line settings may be supplied globally or per object. The return value is
    ``(figure, (3d_axes, *projection_axes))`` and projection-selection details
    are stored in ``figure.visualization_metadata``. Missing objects or
    malformed shapes raise ``ValueError``; missing output parents are created.
    """
    planes = list(planes or [])
    vectors = list(vectors or [])
    rays = list(rays or [])
    points = list(points or [])
    intersections = list(intersections or [])
    all_points = _collect_points(planes, vectors, rays, points, intersections)
    limits = _limits(all_points)
    projections, projection_metadata = _select_projections(
        projections=projections,
        projection_mode=projection_mode,
        force_projections=force_projections,
        min_projection_information=min_projection_information,
        planes=planes,
        vectors=vectors,
        rays=rays,
        points=points,
        intersections=intersections,
        limits=limits,
    )

    global_label_config = _build_label_config(
        label_defaults,
        label_offset=label_offset,
        label_anchor=label_anchor,
        use_leader_line=use_leader_line,
        leader_line_style=leader_line_style,
    )

    fig = plt.figure(figsize=figure_size(size_profile))
    fig.visualization_metadata = {
        "projection_selection": projection_metadata,
        "label_defaults": global_label_config,
    }
    if len(projections) == 1:
        grid = fig.add_gridspec(1, 2, left=0.055, right=0.98, bottom=0.12, top=0.88, wspace=0.28, width_ratios=(1.25, 1.0))
        ax3d = fig.add_subplot(grid[0, 0], projection="3d")
        axes2d = [fig.add_subplot(grid[0, 1])]
    elif len(projections) == 2:
        grid = fig.add_gridspec(2, 2, left=0.045, right=0.985, bottom=0.095, top=0.89, wspace=0.34, hspace=0.35, width_ratios=(1.28, 1.0))
        ax3d = fig.add_subplot(grid[:, 0], projection="3d")
        axes2d = [fig.add_subplot(grid[0, 1]), fig.add_subplot(grid[1, 1])]
    else:
        grid = fig.add_gridspec(2, 2, left=0.055, right=0.98, bottom=0.095, top=0.89, wspace=0.28, hspace=0.34)
        ax3d = fig.add_subplot(grid[0, 0], projection="3d")
        axes2d = [fig.add_subplot(grid[index // 2, index % 2]) for index in range(1, 4)]

    for index, plane in enumerate(planes):
        vertices = _vertices(plane, field=f"planes[{index}]")
        color = plane.get("color", "#B8B8B8")
        edgecolor = plane.get("edgecolor", COLORS["baseline"])
        label = plane.get("label", f"P{index + 1}")
        collection = Poly3DCollection(
            [vertices],
            facecolors=color,
            edgecolors=edgecolor,
            linewidths=float(plane.get("linewidth", 0.8)),
            alpha=float(plane.get("alpha", 0.22)),
        )
        ax3d.add_collection3d(collection)
        centroid = vertices.mean(axis=0)
        label_config = _resolve_label_config(plane, global_label_config)
        anchor = _anchor_from_item(plane, centroid, label_anchor=label_config["label_anchor"], centroid=centroid)
        _label_3d(
            ax3d,
            anchor,
            str(label),
            color=edgecolor,
            limits=limits,
            index=index,
            label_config=label_config,
        )

    for index, vector in enumerate(vectors):
        start, end = _segment_start_end(vector, field=f"vectors[{index}]")
        direction = end - start
        color = vector.get("color", COLORS["alternative"])
        label = vector.get("label", f"v{index + 1}")
        ax3d.quiver(*start, *direction, color=color, linewidth=float(vector.get("linewidth", 1.2)), arrow_length_ratio=0.12, normalize=False)
        label_config = _resolve_label_config(vector, global_label_config)
        anchor = _anchor_from_item(vector, end, label_anchor=label_config["label_anchor"], start=start, end=end)
        _label_3d(
            ax3d,
            anchor,
            str(label),
            color=color,
            limits=limits,
            index=10 + index,
            label_config=label_config,
        )

    for index, ray in enumerate(rays):
        start, end = _segment_start_end(ray, field=f"rays[{index}]", ray=True)
        direction = end - start
        color = ray.get("color", COLORS["model"])
        label = ray.get("label", f"r{index + 1}")
        ax3d.quiver(*start, *direction, color=color, linewidth=float(ray.get("linewidth", 1.2)), arrow_length_ratio=0.10, linestyle=ray.get("linestyle", "-"), normalize=False)
        default_anchor = start + 0.72 * direction
        label_config = _resolve_label_config(ray, global_label_config)
        anchor = _anchor_from_item(ray, default_anchor, label_anchor=label_config["label_anchor"], start=start, end=end)
        _label_3d(
            ax3d,
            anchor,
            str(label),
            color=color,
            limits=limits,
            index=20 + index,
            label_config=label_config,
        )

    for index, point in enumerate(points):
        coordinate = _point(point, field=f"points[{index}]")
        color = point.get("color", COLORS["observed"])
        label = point.get("label", f"A{index + 1}")
        ax3d.scatter(*coordinate, color=color, marker=point.get("marker", "o"), s=float(point.get("size", 26)), edgecolors="white", linewidths=0.6, depthshade=False, label=label)
        label_config = _resolve_label_config(point, global_label_config)
        anchor = _anchor_from_item(point, coordinate, label_anchor=label_config["label_anchor"])
        _label_3d(
            ax3d,
            anchor,
            str(label),
            color=color,
            limits=limits,
            index=30 + index,
            label_config=label_config,
        )

    for index, point in enumerate(intersections):
        coordinate = _point(point, field=f"intersections[{index}]")
        color = point.get("color", COLORS["highlight"])
        label = point.get("label", f"I{index + 1}")
        ax3d.scatter(*coordinate, color=color, marker=point.get("marker", "X"), s=float(point.get("size", 38)), edgecolors="white", linewidths=0.7, depthshade=False, label=label)
        label_config = _resolve_label_config(point, global_label_config)
        anchor = _anchor_from_item(point, coordinate, label_anchor=label_config["label_anchor"])
        _label_3d(
            ax3d,
            anchor,
            str(label),
            color=color,
            limits=limits,
            index=40 + index,
            label_config=label_config,
        )

    ax3d.set_xlim(limits["x"])
    ax3d.set_ylim(limits["y"])
    ax3d.set_zlim(limits["z"])
    ax3d.set_xlabel(axis_label(x_label, x_unit), labelpad=4)
    ax3d.set_ylabel(axis_label(y_label, y_unit), labelpad=4)
    ax3d.set_zlabel(axis_label(z_label, z_unit), labelpad=4)
    if box_aspect == "equal" or box_aspect is None:
        ax3d.set_box_aspect(_data_aspect(limits))
    else:
        ax3d.set_box_aspect(box_aspect)
    style_3d_axes(ax3d, elev=elev, azim=azim)
    ax3d.tick_params(labelsize=7.5, pad=1)
    ax3d.set_title("(a) 三维几何总览", loc="left", fontsize=9, fontweight="bold")

    panel_letters = "bcde"
    for panel_index, (ax, projection) in enumerate(zip(axes2d, projections)):
        first, second, x_axis_label, y_axis_label = _projection_labels(
            projection,
            x_label=x_label,
            y_label=y_label,
            z_label=z_label,
            x_unit=x_unit,
            y_unit=y_unit,
            z_unit=z_unit,
        )
        for index, plane in enumerate(planes):
            vertices = _vertices(plane, field=f"planes[{index}]")
            x_values, y_values = _project(vertices, projection)
            plane_label = plane.get("label", f"P{index + 1}")
            label_config = _resolve_label_config(plane, global_label_config)
            plane_label_offset = _label_offset_2d(label_config, index=panel_index * 20 + index)
            if _normalized_polygon_area(vertices, limits, projection) <= DEGENERATE_AREA_RATIO:
                ax.plot(x_values, y_values, color=plane.get("edgecolor", COLORS["baseline"]), linewidth=float(plane.get("linewidth", 0.8)), alpha=0.70, zorder=1)
                label_x = float(np.nanmean(x_values))
                label_y = float(np.nanmean(y_values))
                _annotate_2d(
                    ax,
                    label_x,
                    label_y,
                    plane_label,
                    offset=plane_label_offset,
                    color=plane.get("edgecolor", COLORS["baseline"]),
                    use_leader_line=label_config["use_leader_line"],
                    leader_line_style=label_config.get("leader_line_style"),
                )
            else:
                patch = Polygon(
                    np.column_stack([x_values, y_values]),
                    closed=True,
                    facecolor=plane.get("color", "#B8B8B8"),
                    edgecolor=plane.get("edgecolor", COLORS["baseline"]),
                    linewidth=float(plane.get("linewidth", 0.8)),
                    alpha=float(plane.get("alpha", 0.22)),
                    zorder=1,
                )
                ax.add_patch(patch)
                label_x = float(np.nanmin(x_values) + 0.68 * (np.nanmax(x_values) - np.nanmin(x_values)))
                label_y = float(np.nanmin(y_values) + 0.73 * (np.nanmax(y_values) - np.nanmin(y_values)))
                _annotate_2d(
                    ax,
                    label_x,
                    label_y,
                    plane_label,
                    offset=plane_label_offset,
                    color=plane.get("edgecolor", COLORS["baseline"]),
                    use_leader_line=label_config["use_leader_line"],
                    leader_line_style=label_config.get("leader_line_style"),
                )
        for index, vector in enumerate(vectors):
            start, end = _segment_start_end(vector, field=f"vectors[{index}]")
            label = vector.get("label", f"v{index + 1}")
            label_config = _resolve_label_config(vector, global_label_config)
            _draw_arrow_2d(
                ax,
                start,
                end,
                projection,
                color=vector.get("color", COLORS["alternative"]),
                linestyle=vector.get("linestyle", "-"),
                label=label,
                label_config=label_config,
                label_index=panel_index * 20 + 5 + index,
                degenerate_note=f"{label}⊥",
                is_degenerate=_normalized_projected_segment_length(start, end, limits, projection) <= DEGENERATE_LENGTH_RATIO,
            )
        for index, ray in enumerate(rays):
            start, end = _segment_start_end(ray, field=f"rays[{index}]", ray=True)
            ray_label = ray.get("label", f"r{index + 1}")
            label_config = _resolve_label_config(ray, global_label_config)
            _draw_arrow_2d(
                ax,
                start,
                end,
                projection,
                color=ray.get("color", COLORS["model"]),
                linestyle=ray.get("linestyle", "-"),
                label=ray_label,
                label_fraction=0.72,
                label_config=label_config,
                label_index=panel_index * 20 + 8 + index,
                degenerate_note=f"{ray_label}⊥",
                is_degenerate=_normalized_projected_segment_length(start, end, limits, projection) <= DEGENERATE_LENGTH_RATIO,
            )
        for index, point in enumerate(points):
            coordinate = _point(point, field=f"points[{index}]")
            x_values, y_values = _project(coordinate[None, :], projection)
            color = point.get("color", COLORS["observed"])
            label = point.get("label", f"A{index + 1}")
            label_config = _resolve_label_config(point, global_label_config)
            ax.scatter(x_values, y_values, color=color, marker=point.get("marker", "o"), s=float(point.get("size", 24)), edgecolors="white", linewidths=0.6, zorder=5)
            _annotate_2d(
                ax,
                float(x_values[0]),
                float(y_values[0]),
                label,
                offset=_label_offset_2d(label_config, index=panel_index * 20 + 12 + index),
                color=color,
                use_leader_line=label_config["use_leader_line"],
                leader_line_style=label_config.get("leader_line_style"),
            )
        for index, point in enumerate(intersections):
            coordinate = _point(point, field=f"intersections[{index}]")
            x_values, y_values = _project(coordinate[None, :], projection)
            color = point.get("color", COLORS["highlight"])
            label = point.get("label", f"I{index + 1}")
            label_config = _resolve_label_config(point, global_label_config)
            ax.scatter(x_values, y_values, color=color, marker=point.get("marker", "X"), s=float(point.get("size", 34)), edgecolors="white", linewidths=0.7, zorder=6)
            _annotate_2d(
                ax,
                float(x_values[0]),
                float(y_values[0]),
                label,
                offset=_label_offset_2d(label_config, index=panel_index * 20 + 15 + index),
                color=color,
                use_leader_line=label_config["use_leader_line"],
                leader_line_style=label_config.get("leader_line_style"),
            )
        ax.set_xlim(limits[first])
        ax.set_ylim(limits[second])
        ax.set_xlabel(x_axis_label)
        ax.set_ylabel(y_axis_label)
        style_axes(ax, grid="both")
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(f"({panel_letters[panel_index]}) {projection.upper()} 投影", loc="left", fontsize=9, fontweight="bold")

    save_figure(fig, output_path, preserve_size=True)
    return fig, (ax3d, *axes2d)

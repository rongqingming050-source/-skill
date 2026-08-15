from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .common import dump_yaml, relative_to


def _union_area(rectangles: list[tuple[float, float, float, float]]) -> float:
    if not rectangles:
        return 0.0
    x0 = min(item[0] for item in rectangles)
    y0 = min(item[1] for item in rectangles)
    x1 = max(item[2] for item in rectangles)
    y1 = max(item[3] for item in rectangles)
    return max(0.0, x1 - x0) * max(0.0, y1 - y0)


def _outside_page(
    rectangle: tuple[float, float, float, float], width: float, height: float
) -> bool:
    x0, y0, x1, y1 = rectangle
    return x0 < -1 or y0 < -1 or x1 > width + 1 or y1 > height + 1


def run_pdf_check(task_root: Path, project: Path, pdf_path: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    pages: list[dict[str, Any]] = []
    render_dir = task_root / "paper_stage" / "pdf_preview" / "pages"
    render_dir.mkdir(parents=True, exist_ok=True)
    for old in render_dir.glob("page-*.png"):
        old.unlink()

    try:
        import fitz
    except ImportError:
        report = {
            "status": "failed",
            "errors": ["缺少 PyMuPDF，无法执行 PDF 页面客观检查"],
            "warnings": [],
            "pages": [],
        }
        dump_yaml(project / "pdf_check_report.yaml", report)
        return report

    try:
        document = fitz.open(pdf_path)
    except Exception as exc:
        report = {
            "status": "failed",
            "errors": [f"PDF 无法打开: {exc}"],
            "warnings": [],
            "pages": [],
        }
        dump_yaml(project / "pdf_check_report.yaml", report)
        return report
    if document.page_count == 0:
        errors.append("生成的 PDF 页数为零")

    heading_pattern = re.compile(r"^(?:[一二三四五六七八九十]+、|\d+(?:\.\d+)*\s+).{1,30}$")
    for page_index, page in enumerate(document, start=1):
        rect = page.rect
        blocks = page.get_text("blocks")
        text = page.get_text("text").strip()
        image_infos = page.get_image_info()
        drawings = page.get_drawings()
        image_count = len(image_infos)
        drawings_count = len(drawings)
        rectangles: list[tuple[float, float, float, float]] = []
        overflow_blocks = 0
        overflow_images = 0
        overflow_drawings = 0
        for block in blocks:
            x0, y0, x1, y1 = (float(block[0]), float(block[1]), float(block[2]), float(block[3]))
            rectangles.append((x0, y0, x1, y1))
            if _outside_page((x0, y0, x1, y1), float(rect.width), float(rect.height)):
                overflow_blocks += 1
        for info in image_infos:
            bbox = tuple(float(value) for value in info["bbox"])
            rectangles.append(bbox)
            if _outside_page(bbox, float(rect.width), float(rect.height)):
                overflow_images += 1
        for drawing in drawings:
            drawing_rect = drawing.get("rect")
            if drawing_rect is None:
                continue
            bbox = tuple(float(value) for value in drawing_rect)
            rectangles.append(bbox)
            if _outside_page(bbox, float(rect.width), float(rect.height)):
                overflow_drawings += 1
        if not text and image_count == 0 and drawings_count == 0:
            errors.append(f"第 {page_index} 页为空白页")
        if overflow_blocks:
            errors.append(f"第 {page_index} 页有 {overflow_blocks} 个内容块越过页面边界")
        if overflow_images:
            errors.append(f"第 {page_index} 页有 {overflow_images} 张图片越过页面边界")
        if overflow_drawings:
            errors.append(f"第 {page_index} 页有 {overflow_drawings} 个绘图对象越过页面边界")
        replacement_count = text.count("�") + text.count("□")
        if replacement_count >= 3:
            errors.append(f"第 {page_index} 页疑似存在字体缺字或乱码，共 {replacement_count} 处")
        coverage = _union_area(rectangles) / max(float(rect.width * rect.height), 1.0)
        if len(text) < 30 and image_count == 0 and page_index < document.page_count:
            warnings.append(f"第 {page_index} 页文字很少，可能存在异常留白")
        if blocks:
            last = max(blocks, key=lambda item: float(item[1]))
            last_text = str(last[4]).strip().replace("\n", " ")
            if float(last[1]) > rect.height * 0.82 and heading_pattern.match(last_text):
                warnings.append(f"第 {page_index} 页页底疑似出现孤立标题：{last_text[:40]}")
        pixmap = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
        rendered = render_dir / f"page-{page_index:03d}.png"
        pixmap.save(rendered)
        pages.append(
            {
                "page": page_index,
                "text_characters": len(text),
                "images": image_count,
                "drawings": drawings_count,
                "content_coverage": round(coverage, 4),
                "overflow_blocks": overflow_blocks,
                "overflow_images": overflow_images,
                "overflow_drawings": overflow_drawings,
                "rendered_preview": relative_to(rendered, task_root),
            }
        )
    document.close()
    status = "failed" if errors else "passed_with_warnings" if warnings else "passed"
    report = {
        "status": status,
        "pdf": relative_to(pdf_path, task_root),
        "page_count": len(pages),
        "checks": [
            "blank_page",
            "page_boundary_overflow",
            "missing_glyph_markers",
            "sparse_page_warning",
            "orphan_heading_warning",
        ],
        "errors": errors,
        "warnings": warnings,
        "pages": pages,
        "manual_review_still_required": [
            "图表是否应提前或后移",
            "长表是否需要拆分",
            "整体页面美观与信息密度",
        ],
    }
    dump_yaml(project / "pdf_check_report.yaml", report)
    return report

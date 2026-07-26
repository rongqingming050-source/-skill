"""Migrate legacy subagent chart cards to the canonical card schema.

The migration is deterministic and conservative: unavailable page/figure
evidence remains ``None`` and no chart semantics or data values are invented.
Run from the repository root with ``python 画图手/data/normalize_legacy_cards.py``.
"""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
LEGACY_DIR = ROOT / "subagent_reports"
CARD_FIELDS = (
    "source_id", "年份", "题号", "论文标题", "来源链接", "页码", "原图或原表编号",
    "图表类型", "对应问题", "核心表达目标", "输入数据形式", "横纵轴设计", "视觉编码",
    "版式特点", "优秀做法", "存在的问题", "可复用规则", "推荐模板", "证据状态",
)


def _read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _source_key(item: dict) -> tuple:
    return (int(item["年份"]), str(item["题号"]), str(item["论文标题"]), str(item["来源"]))


def migrate() -> tuple[int, int]:
    paths = sorted(LEGACY_DIR.glob("*_cards.jsonl"))
    records = [item for path in paths for item in _read(path)]
    if records and all("来源" not in item and "来源链接" in item for item in records):
        source_count = len({item.get("source_id") for item in records})
        return len(records), source_count
    source_keys = sorted({_source_key(item) for item in records})
    source_numbers = {key: index + 1 for index, key in enumerate(source_keys)}
    for path in paths:
        # Rebuild by matching the original record sequence rather than list
        # membership, which would be ambiguous for duplicate dictionaries.
        output = []
        for item in _read(path):
            key = _source_key(item)
            year, question, _, url = key
            output.append({
                "source_id": f"CUMCM-{year}-{question}-{source_numbers[key]:02d}",
                "年份": year,
                "题号": question,
                "论文标题": item.get("论文标题"),
                "来源链接": url,
                "页码": None,
                "原图或原表编号": None,
                "图表类型": item.get("图表类型"),
                "对应问题": item.get("对应任务"),
                "核心表达目标": item.get("核心表达目标"),
                "输入数据形式": item.get("适用数据"),
                "横纵轴设计": item.get("横纵轴设计"),
                "视觉编码": "；".join(value for value in (item.get("颜色与线型规则"), item.get("图例与图注规则")) if value),
                "版式特点": item.get("版式特点"),
                "优秀做法": item.get("优秀做法"),
                "存在的问题": item.get("常见问题"),
                "可复用规则": item.get("可复用规则"),
                "推荐模板": item.get("可复用模板") or "待补充",
                "证据状态": "部分确认（仅来源链接）",
            })
            missing = [field for field in CARD_FIELDS if field not in output[-1]]
            if missing:
                raise RuntimeError(f"missing canonical fields: {missing}")
        path.write_text("\n".join(json.dumps(item, ensure_ascii=False) for item in output) + "\n", encoding="utf-8")

    manifest = {
        "schema": "chart_card_schema.v1",
        "status": "migrated",
        "source_files": [path.name for path in paths],
        "record_count": len(records),
        "source_count": len(source_keys),
        "unavailable_evidence_preserved_as_null": True,
        "field_mapping": {
            "来源": "来源链接",
            "对应任务": "对应问题",
            "适用数据": "输入数据形式",
            "颜色与线型规则 + 图例与图注规则": "视觉编码",
            "常见问题": "存在的问题",
            "可复用模板": "推荐模板",
        },
    }
    (ROOT / "legacy_cards_migration_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(records), len(source_keys)


if __name__ == "__main__":
    count, sources = migrate()
    print(json.dumps({"status": "migrated", "records": count, "sources": sources}, ensure_ascii=False))

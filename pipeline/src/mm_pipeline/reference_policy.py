from __future__ import annotations

import re
from collections import Counter
from typing import Any, Iterable


ALLOWED_REFERENCE_KINDS = frozenset({"external_academic", "standard", "technical"})

_REFERENCE_KEY = re.compile(r"^[A-Za-z0-9_.:+-]+$")
_FORBIDDEN_KEY = re.compile(
    r"(?:^|[-_.:])(?:problem|problemstatement|contestproblem|originalproblem|"
    r"attachment|appendixdata|internal|integrated|generatedresult|codeoutput)(?:$|[-_.:])",
    flags=re.IGNORECASE,
)
_FORBIDDEN_TEXT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "竞赛题目或题目标题",
        re.compile(
            r"(?:全国大学生数学建模竞赛|高教社杯|数学建模竞赛).{0,40}"
            r"(?:竞赛题目|赛题|[A-ZＡ-Ｚ]\s*题)",
            flags=re.IGNORECASE | re.DOTALL,
        ),
    ),
    (
        "题目附件或附件数据文件",
        re.compile(
            r"(?:[A-ZＡ-Ｚ]\s*题\s*)?附件(?:\s*[:：])?.{0,100}"
            r"(?:xlsx?|csv|数据|数据表|图片|图像|文件)?",
            flags=re.IGNORECASE | re.DOTALL,
        ),
    ),
    (
        "内部成果、代码输出或本文结果",
        re.compile(
            r"内部(?:资料|成果|建模成果)|内部建模成果|统筹整合(?:稿|版)|四问统筹|"
            r"上游成果包|代码(?:运行)?输出|代码结果|运行输出|本文(?:自行)?(?:得到|生成)的结果|作者整理",
            flags=re.IGNORECASE,
        ),
    ),
)


def extract_citation_keys(text: str) -> list[str]:
    keys: list[str] = []
    for raw in re.findall(r"\\cite\w*\s*(?:\[[^]]*\]\s*)*\{([^}]+)\}", text):
        keys.extend(item.strip() for item in raw.split(",") if item.strip())
    return keys


def prohibited_reference_reason(
    *, key: str, content: str, source_kind: str | None = None
) -> str | None:
    kind = (source_kind or "").strip().lower()
    if kind and kind not in ALLOWED_REFERENCE_KINDS:
        return f"来源类别 {source_kind!r} 不属于允许的外部文献、标准或技术资料"
    if _FORBIDDEN_KEY.search(key):
        return "文献键表明该条目是题目、附件或内部成果"
    for label, pattern in _FORBIDDEN_TEXT_PATTERNS:
        if pattern.search(content):
            return label
    return None


def validate_reference_config(paper: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    references = paper.get("references")
    citations = paper.get("background_citation_keys", [])
    if not isinstance(references, list):
        return ["paper.references 必须是列表；没有外部文献时请使用空列表"]
    if not isinstance(citations, list) or any(not isinstance(item, str) or not item.strip() for item in citations):
        errors.append("paper.background_citation_keys 必须是文献键字符串列表")
        citations = []

    keys: list[str] = []
    for index, reference in enumerate(references):
        context = f"paper.references[{index}]"
        if not isinstance(reference, dict):
            errors.append(f"{context} 必须是映射")
            continue
        key = str(reference.get("key") or "").strip()
        source_kind = str(reference.get("source_kind") or "").strip()
        fields = reference.get("fields")
        if not key:
            errors.append(f"{context} 缺少 key")
            continue
        keys.append(key)
        if not _REFERENCE_KEY.fullmatch(key):
            errors.append(f"{context}.key 不是合法的 BibTeX 文献键: {key}")
        if not source_kind:
            errors.append(
                f"文献 {key} 缺少 source_kind；只允许 external_academic、standard 或 technical"
            )
        elif source_kind.lower() not in ALLOWED_REFERENCE_KINDS:
            errors.append(
                f"文献 {key} 的 source_kind={source_kind!r} 不允许；题目、附件和内部成果不得作为参考文献"
            )
        if not isinstance(fields, dict) or not fields:
            errors.append(f"文献 {key} 的 fields 必须是非空映射")
            content = ""
        else:
            content = " ".join(str(value) for value in fields.values())
        reason = prohibited_reference_reason(key=key, content=content, source_kind=source_kind or None)
        if reason:
            errors.append(f"文献 {key} 被禁止：{reason}；题目和附件只能在正文中作为题设或数据来源说明")

    duplicates = sorted(key for key, count in Counter(keys).items() if count > 1)
    if duplicates:
        errors.append("参考文献键重复: " + ", ".join(duplicates))
    known = set(keys)
    cited = {item.strip() for item in citations if isinstance(item, str) and item.strip()}
    missing = sorted(cited - known)
    unused = sorted(known - cited)
    if missing:
        errors.append("正文引用了不存在的参考文献: " + ", ".join(missing))
    if unused:
        errors.append("参考文献未在正文实际引用: " + ", ".join(unused))
    return errors


def _bibtex_entries(text: str) -> list[tuple[str, str]]:
    starts = list(re.finditer(r"(?m)^\s*@\w+\s*\{\s*([^,\s]+)\s*,", text))
    entries: list[tuple[str, str]] = []
    for index, match in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(text)
        entries.append((match.group(1).strip(), text[match.start() : end]))
    return entries


def bibtex_policy_errors(text: str, cited_keys: Iterable[str]) -> list[str]:
    errors: list[str] = []
    entries = _bibtex_entries(text)
    if text.strip() and not entries:
        return ["references.bib 含内容但未解析到合法 BibTeX 条目"]
    keys = [key for key, _ in entries]
    duplicates = sorted(key for key, count in Counter(keys).items() if count > 1)
    if duplicates:
        errors.append("BibTeX 文献键重复: " + ", ".join(duplicates))
    for key, block in entries:
        source_kind_match = re.search(
            r"(?im)^\s*sourcekind\s*=\s*[\{\"]([^}\"]+)", block
        )
        source_kind = source_kind_match.group(1).strip() if source_kind_match else None
        reason = prohibited_reference_reason(key=key, content=block, source_kind=source_kind)
        if reason:
            errors.append(f"BibTeX 条目 {key} 被禁止：{reason}")
    known = set(keys)
    cited = {item for item in cited_keys if item}
    missing = sorted(cited - known)
    unused = sorted(known - cited)
    if missing:
        errors.append("文献引用键不存在: " + ", ".join(missing))
    if unused:
        errors.append("BibTeX 条目未在正文实际引用: " + ", ".join(unused))
    return errors


def thebibliography_policy_errors(text: str) -> list[str]:
    errors: list[str] = []
    citations = set(extract_citation_keys(text))
    bodies = re.findall(
        r"\\begin\{thebibliography\}\{[^}]*\}(.*?)\\end\{thebibliography\}",
        text,
        flags=re.DOTALL,
    )
    entries: list[tuple[str, str]] = []
    for body in bodies:
        matches = list(re.finditer(r"\\bibitem(?:\[[^]]*\])?\{([^}]+)\}", body))
        for index, match in enumerate(matches):
            end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
            entries.append((match.group(1).strip(), body[match.end() : end]))
    keys = [key for key, _ in entries]
    duplicates = sorted(key for key, count in Counter(keys).items() if count > 1)
    if duplicates:
        errors.append("thebibliography 文献键重复: " + ", ".join(duplicates))
    for key, content in entries:
        reason = prohibited_reference_reason(key=key, content=content)
        if reason:
            errors.append(f"参考文献 {key} 被禁止：{reason}；题目和附件不得使用 \\cite")
    known = set(keys)
    missing = sorted(citations - known)
    unused = sorted(known - citations)
    if missing:
        errors.append("正文引用了不存在的 \\bibitem: " + ", ".join(missing))
    if unused:
        errors.append("参考文献未在正文实际引用: " + ", ".join(unused))
    return errors

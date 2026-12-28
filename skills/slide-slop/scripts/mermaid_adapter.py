"""Mermaid Adapter — clean-room primary diagram grammar/IR for slide-slop.

Implements the Mermaid-as-primary-kit architecture (clean-room internal port):
1. Parse Mermaid diagrams (flowchart/graph, timeline, quadrantChart, xychart-beta)
   into a typed, mutable `MermaidDocument` AST with diagnostics, classes,
   directives, theme/config metadata, and `to_dict()/from_dict()` serialization.
2. Convert the AST into grounded slide fields (`milestones`, `matrix`, `pairs`,
   `steps`, `flywheel_nodes`, `pillars`, `flowchart`).
3. Emit canonical Mermaid source from structured slide drafts so every diagram
   plan carries a human-reviewable, editable Mermaid representation.

Not a runtime dependency on mermaid-js / Node / Chromium or third-party packages.
Only stdlib + PyYAML.

Custom slide-slop extensions (valid Mermaid comments, ignored by standard tools):
    %% visual: pipeline | funnel | flywheel | pillars | flowchart
    %% center: <flywheel center label>
    %% unit: <unit label>
    %% callout: <bottom callout>

Usage:
    python skills/slide-slop/scripts/mermaid_adapter.py --parse file.mmd
    python skills/slide-slop/scripts/mermaid_adapter.py --check file.mmd
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

SUPPORTED_TYPES = {
    "flowchart", "graph", "timeline", "quadrantChart", "xychart-beta",
}
UNSUPPORTED_KNOWN_TYPES = {
    "sequenceDiagram", "gantt", "pie", "classDiagram", "stateDiagram",
    "stateDiagram-v2", "erDiagram", "journey", "gitGraph", "mindmap",
    "architecture-beta", "block-beta", "sankey-beta", "requirementDiagram",
    "C4Context", "C4Container", "C4Component",
}
MERMAID_START_RE = re.compile(
    r"^\s*(?:%%\{init:.*?\}%%\s*)*(?:flowchart|graph|timeline|quadrantChart|xychart-beta|"
    + "|".join(sorted(UNSUPPORTED_KNOWN_TYPES))
    + r")\b"
)
FORBIDDEN_COLOR_RE = re.compile(
    r"(?:gradient|linear-gradient|radial-gradient|#(?:8b5cf6|7c3aed|a855f7|6d28d9|9333ea|"
    r"c026d3|d946ef|e879f9|ff00ff|f0f|purple|magenta|violet))",
    re.IGNORECASE,
)
NODE_ID_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

# Ordered longest-delimiter first to avoid ambiguous matches.
SHAPE_PATTERNS: list[tuple[str, str, str]] = [
    ("(((", ")))", "double_circle"),
    ("((", "))", "circle"),
    ("([", "])", "stadium"),
    ("[[", "]]", "subroutine"),
    ("[(", ")]", "cylinder"),
    ("{{", "}}", "hexagon"),
    ("[/", "\\]", "trapezoid_alt"),
    ("[\\", "/]", "trapezoid"),
    ("[/", "/]", "parallelogram"),
    ("[\\", "\\]", "parallelogram_alt"),
    ("[", "]", "rect"),
    ("(", ")", "round"),
    ("{", "}", "diamond"),
    (">", "]", "flag"),
]


@dataclass
class Diagnostic:
    severity: str  # ERROR | WARNING | INFO
    code: str
    message: str
    line: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {"severity": self.severity, "code": self.code, "message": self.message, "line": self.line}


@dataclass
class MermaidNode:
    id: str
    label: str
    shape: str = "rect"
    classes: set[str] = field(default_factory=set)
    style: dict[str, str] = field(default_factory=dict)
    group: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "label": self.label,
            "shape": self.shape,
            "classes": sorted(self.classes),
            "style": dict(self.style),
            "group": self.group,
        }


@dataclass
class MermaidEdge:
    source: str
    target: str
    label: str = ""
    style: str = "solid"      # solid | dotted | thick
    arrow_start: bool = False
    arrow_end: bool = True
    marker_end: str = "arrow"  # arrow | circle | cross | none

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "target": self.target,
            "label": self.label,
            "style": self.style,
            "arrow_start": self.arrow_start,
            "arrow_end": self.arrow_end,
            "marker_end": self.marker_end,
        }


@dataclass
class MermaidDocument:
    diagram_type: str
    raw_source: str
    direction: str = "LR"
    title: str = ""
    acc_title: str = ""
    acc_descr: str = ""
    config: dict[str, Any] = field(default_factory=dict)
    theme_variables: dict[str, Any] = field(default_factory=dict)
    directives: dict[str, str] = field(default_factory=dict)
    nodes: dict[str, MermaidNode] = field(default_factory=dict)
    edges: list[MermaidEdge] = field(default_factory=list)
    groups: dict[str, dict[str, Any]] = field(default_factory=dict)
    timeline_sections: list[dict[str, Any]] = field(default_factory=list)
    quadrant: dict[str, Any] = field(default_factory=dict)
    xychart: dict[str, Any] = field(default_factory=dict)
    classes_def: dict[str, dict[str, str]] = field(default_factory=dict)
    diagnostics: list[Diagnostic] = field(default_factory=list)

    def add_node(self, nid: str, label: str | None = None, shape: str = "rect",
                 classes: list[str] | None = None, group: str | None = None) -> MermaidNode:
        if nid in self.nodes:
            node = self.nodes[nid]
            if label and label != nid and (node.label == nid or not node.label):
                node.label = label
            if shape and shape != "rect":
                node.shape = shape
            if classes:
                node.classes.update(classes)
            if group and not node.group:
                node.group = group
            return node
        node = MermaidNode(
            id=nid,
            label=label if label is not None else nid,
            shape=shape or "rect",
            classes=set(classes or []),
            group=group,
        )
        self.nodes[nid] = node
        if group and group in self.groups:
            self.groups[group]["nodes"].append(nid)
        return node

    def add_diag(self, severity: str, code: str, message: str, line: int = 0) -> None:
        self.diagnostics.append(Diagnostic(severity=severity, code=code, message=message, line=line))

    def to_dict(self) -> dict[str, Any]:
        return {
            "diagram_type": self.diagram_type,
            "raw_source": self.raw_source,
            "direction": self.direction,
            "title": self.title,
            "acc_title": self.acc_title,
            "acc_descr": self.acc_descr,
            "config": copy.deepcopy(self.config),
            "theme_variables": copy.deepcopy(self.theme_variables),
            "directives": dict(self.directives),
            "nodes": [n.to_dict() for n in self.nodes.values()],
            "edges": [e.to_dict() for e in self.edges],
            "groups": copy.deepcopy(self.groups),
            "timeline_sections": copy.deepcopy(self.timeline_sections),
            "quadrant": copy.deepcopy(self.quadrant),
            "xychart": copy.deepcopy(self.xychart),
            "classes_def": copy.deepcopy(self.classes_def),
            "diagnostics": [d.to_dict() for d in self.diagnostics],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MermaidDocument":
        doc = cls(
            diagram_type=str(data.get("diagram_type") or "flowchart"),
            raw_source=str(data.get("raw_source") or ""),
            direction=str(data.get("direction") or "LR"),
            title=str(data.get("title") or ""),
            acc_title=str(data.get("acc_title") or ""),
            acc_descr=str(data.get("acc_descr") or ""),
            config=copy.deepcopy(data.get("config") or {}),
            theme_variables=copy.deepcopy(data.get("theme_variables") or {}),
            directives=dict(data.get("directives") or {}),
            edges=[MermaidEdge(**e) for e in (data.get("edges") or [])],
            groups=copy.deepcopy(data.get("groups") or {}),
            timeline_sections=copy.deepcopy(data.get("timeline_sections") or []),
            quadrant=copy.deepcopy(data.get("quadrant") or {}),
            xychart=copy.deepcopy(data.get("xychart") or {}),
            classes_def=copy.deepcopy(data.get("classes_def") or {}),
            diagnostics=[Diagnostic(**d) for d in (data.get("diagnostics") or [])],
        )
        for n in data.get("nodes") or []:
            node = MermaidNode(
                id=str(n.get("id")),
                label=str(n.get("label") if n.get("label") is not None else n.get("id")),
                shape=str(n.get("shape") or "rect"),
                classes=set(n.get("classes") or []),
                style=dict(n.get("style") or {}),
                group=n.get("group"),
            )
            doc.nodes[node.id] = node
        return doc


# ---------------------------------------------------------------------------
# Text / label helpers
# ---------------------------------------------------------------------------

def _clean_label(raw: str) -> str:
    s = str(raw or "").strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        s = s[1:-1]
    s = re.sub(r"<br\s*/?>", " — ", s, flags=re.IGNORECASE)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _strip_comment(line: str) -> str:
    """Strip inline %% comments while preserving %%{init...}%% lines."""
    s = line.rstrip()
    if re.match(r"^\s*%%\{.*\}%%\s*$", s):
        return s
    idx = s.find("%%")
    if idx != -1:
        s = s[:idx]
    return s.rstrip()


def _split_semicolons(line: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    in_quote: str | None = None
    for ch in line:
        if in_quote:
            buf.append(ch)
            if ch == in_quote:
                in_quote = None
            continue
        if ch in ('"', "'"):
            in_quote = ch
            buf.append(ch)
            continue
        if ch == ";":
            seg = "".join(buf).strip()
            if seg:
                parts.append(seg)
            buf = []
            continue
        buf.append(ch)
    seg = "".join(buf).strip()
    if seg:
        parts.append(seg)
    return parts


def _to_float(raw: Any) -> float | None:
    s = str(raw).strip().replace(" ", "")
    if not s:
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts) == 2 and len(parts[1]) != 3:
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def _extract_title_unit(raw_title: str) -> tuple[str, str]:
    t = str(raw_title or "").strip()
    if not t:
        return "", ""
    m = re.search(r"\(([^)]+)\)\s*$", t)
    if m:
        return t[: m.start()].strip(), m.group(1).strip()
    if re.fullmatch(r"%|VND|VNĐ|USD|EUR|JPY|tỷ(?:\s*[A-Za-zÀ-ỹ]+)?|triệu(?:\s*[A-Za-zÀ-ỹ]+)?|nghìn(?:\s*[A-Za-zÀ-ỹ]+)?|người|khách hàng|lượt|dự án", t, re.IGNORECASE):
        return "", t
    return t, ""


def _check_forbidden_style(owner: str, props: dict[str, str], doc: MermaidDocument, line: int = 0) -> None:
    for k, v in props.items():
        if FORBIDDEN_COLOR_RE.search(str(v)):
            doc.add_diag(
                "WARNING",
                "MM-STYLE-OVERRIDE",
                f"{owner} dùng màu/style slop bị cấm ({k}={v}) -> tự động ghi đè bằng palette brand/NDR.",
                line,
            )
        elif k in {"fill", "stroke", "color", "background"}:
            # Record an informational override for external colors (renderer enforces brand palette)
            if "themeVariables/classDef" not in owner and not str(v).lower().startswith("var("):
                doc.add_diag(
                    "INFO",
                    "MM-STYLE-OVERRIDE",
                    f"{owner}: màu ngoài ({k}={v}) được map sang palette brand/NDR khi render.",
                    line,
                )


# ---------------------------------------------------------------------------
# Flowchart parser
# ---------------------------------------------------------------------------

def _parse_node_ref(s: str, pos: int) -> dict[str, Any] | None:
    n = len(s)
    while pos < n and s[pos] in " \t":
        pos += 1
    if pos >= n:
        return None
    m = NODE_ID_RE.match(s, pos)
    if not m:
        return None
    nid = m.group(0)
    pos = m.end()
    classes: list[str] = []

    def _read_inline_classes(p: int) -> int:
        while s.startswith(":::", p):
            cm = re.match(r":::([A-Za-z_][\w\-]*)", s[p:])
            if not cm:
                break
            classes.append(cm.group(1))
            p += cm.end()
        return p

    pos = _read_inline_classes(pos)

    label = nid
    shape = "rect"
    shape_pos = pos
    while shape_pos < n and s[shape_pos] in " \t":
        shape_pos += 1
    for open_d, close_d, sname in SHAPE_PATTERNS:
        if not s.startswith(open_d, shape_pos):
            continue
        content_start = shape_pos + len(open_d)
        matched = False
        if content_start < n and s[content_start] in ('"', "'"):
            q = s[content_start]
            q_end = s.find(q, content_start + 1)
            if q_end != -1:
                after = q_end + 1
                while after < n and s[after] in " \t":
                    after += 1
                if s.startswith(close_d, after):
                    label = _clean_label(s[content_start + 1 : q_end])
                    shape = sname
                    pos = after + len(close_d)
                    matched = True
        if matched:
            break
        close_idx = s.find(close_d, content_start)
        if close_idx != -1:
            label = _clean_label(s[content_start:close_idx])
            shape = sname
            pos = close_idx + len(close_d)
            break

    pos = _read_inline_classes(pos)
    return {"id": nid, "label": label, "shape": shape, "classes": classes, "pos": pos}


def _parse_edge_op(s: str, pos: int) -> dict[str, Any] | None:
    n = len(s)
    while pos < n and s[pos] in " \t":
        pos += 1
    if pos >= n:
        return None

    bare_ops: list[tuple[str, str, bool, bool, str]] = [
        ("<-->", "solid", True, True, "arrow"),
        ("o--o", "solid", True, True, "circle"),
        ("x--x", "solid", True, True, "cross"),
        ("-.->", "dotted", False, True, "arrow"),
        ("-.-", "dotted", False, False, "none"),
        ("==>", "thick", False, True, "arrow"),
        ("===", "thick", False, False, "none"),
        ("-->", "solid", False, True, "arrow"),
        ("---", "solid", False, False, "none"),
        ("--o", "solid", False, True, "circle"),
        ("--x", "solid", False, True, "cross"),
    ]
    # Prefer longer tokens; but `--o`/`--x` start with `--` while `-->` starts with `--` and doesn't conflict.
    for op, style, a_start, a_end, marker in bare_ops:
        if s.startswith(op, pos):
            end = pos + len(op)
            label = ""
            if end < n and s[end] == "|":
                close = s.find("|", end + 1)
                if close != -1:
                    label = _clean_label(s[end + 1 : close])
                    end = close + 1
            return {
                "label": label, "style": style, "arrow_start": a_start,
                "arrow_end": a_end, "marker_end": marker, "end_pos": end,
            }

    # Inline-labeled operators: `-- text -->`, `-. text .->`, `== text ==>`
    labeled_patterns: list[tuple[str, str, bool, bool]] = [
        (r"--\s+(.+?)\s+-->", "solid", False, True),
        (r"--\s+(.+?)\s+---", "solid", False, False),
        (r"-\.\s*(.+?)\s*\.->", "dotted", False, True),
        (r"-\.\s*(.+?)\s*\.-", "dotted", False, False),
        (r"==\s*(.+?)\s*==>", "thick", False, True),
        (r"==\s*(.+?)\s*===", "thick", False, False),
        (r"<\s*--\s*(.+?)\s*--", "solid", True, False),
    ]
    for pat, style, a_start, a_end in labeled_patterns:
        m = re.match(pat, s[pos:])
        if m:
            end = pos + m.end()
            label = _clean_label(m.group(1))
            return {
                "label": label, "style": style, "arrow_start": a_start,
                "arrow_end": a_end,
                "marker_end": "arrow" if a_end else "none",
                "end_pos": end,
            }

    if s.startswith("<--", pos) and not s.startswith("<-->", pos):
        end = pos + 3
        label = ""
        if end < n and s[end] == "|":
            close = s.find("|", end + 1)
            if close != -1:
                label = _clean_label(s[end + 1 : close])
                end = close + 1
        return {
            "label": label, "style": "solid", "arrow_start": True,
            "arrow_end": False, "marker_end": "none", "end_pos": end,
        }
    return None


def _parse_style_props(rest: str) -> dict[str, str]:
    props: dict[str, str] = {}
    for part in [p.strip() for p in rest.split(",") if p.strip()]:
        if ":" in part:
            k, v = part.split(":", 1)
            props[k.strip()] = v.strip().rstrip(";")
    return props


def _parse_flowchart(doc: MermaidDocument, body: list[tuple[int, str]]) -> None:
    group_stack: list[str] = []
    sg_counter = 0

    for line_no, raw_line in body:
        line = raw_line.strip()
        if not line:
            continue
        for stmt in _split_semicolons(line):
            st = stmt.strip()
            if not st:
                continue
            if re.match(r"^direction\s+(?:TB|TD|BT|RL|LR)\s*$", st, re.IGNORECASE):
                continue
            m_sg = re.match(r"^subgraph\s+(?:([A-Za-z_][\w\-]*)\s*)?(?:\[(.+?)\])?\s*$", st)
            if m_sg:
                sg_counter += 1
                sid = m_sg.group(1) or f"sg{sg_counter}"
                title = _clean_label(m_sg.group(2) or sid)
                doc.groups[sid] = {"id": sid, "title": title, "nodes": []}
                group_stack.append(sid)
                if sid not in doc.nodes and not m_sg.group(1):
                    pass
                continue
            if st.lower() == "end":
                if group_stack:
                    group_stack.pop()
                continue
            cur_group = group_stack[-1] if group_stack else None

            if st.startswith("classDef "):
                m_cd = re.match(r"^classDef\s+([A-Za-z_][\w\-]*)\s+(.+)$", st)
                if m_cd:
                    cname, rest = m_cd.group(1), m_cd.group(2)
                    props = _parse_style_props(rest)
                    doc.classes_def[cname] = props
                    _check_forbidden_style(f"classDef '{cname}'", props, doc, line_no)
                continue
            if st.startswith("class "):
                m_cl = re.match(r"^class\s+(.+?)\s+([A-Za-z_][\w\-]*)\s*$", st)
                if m_cl:
                    ids = [x.strip() for x in m_cl.group(1).split(",") if x.strip()]
                    cname = m_cl.group(2)
                    for nid in ids:
                        doc.add_node(nid, group=cur_group).classes.add(cname)
                continue
            if st.startswith("style "):
                m_st = re.match(r"^style\s+([A-Za-z_][\w\-]*)\s+(.+)$", st)
                if m_st:
                    nid, rest = m_st.group(1), m_st.group(2)
                    props = _parse_style_props(rest)
                    node = doc.add_node(nid, group=cur_group)
                    node.style.update(props)
                    _check_forbidden_style(f"style '{nid}'", props, doc, line_no)
                continue
            if st.startswith("linkStyle "):
                doc.add_diag("INFO", "MM-STYLE-OVERRIDE", "linkStyle được map sang màu connector của brand/NDR.", line_no)
                continue
            if st.startswith("click "):
                continue
            if re.match(r"^(?:accTitle|accDescr)\s*:", st):
                continue

            # Node / edge chain statement
            pos = 0
            ref = _parse_node_ref(st, pos)
            if ref is None:
                doc.add_diag("ERROR", "MM-PARSE-10", f"Không parse được câu lệnh flowchart: '{st}'", line_no)
                continue
            node_map = {ref["id"]: doc.add_node(ref["id"], ref["label"], ref["shape"], ref["classes"], cur_group)}
            pos = ref["pos"]
            last_id = ref["id"]
            progressed = True
            while progressed:
                progressed = False
                while pos < len(st) and st[pos] in " \t":
                    pos += 1
                if pos >= len(st):
                    break
                op = _parse_edge_op(st, pos)
                if op is None:
                    break
                pos = op["end_pos"]
                targets: list[dict[str, Any]] = []
                while True:
                    while pos < len(st) and st[pos] in " \t":
                        pos += 1
                    t_ref = _parse_node_ref(st, pos)
                    if t_ref is None:
                        doc.add_diag("ERROR", "MM-PARSE-11", f"Thiếu node đích sau toán tử '{(st[pos-3:pos] or '').strip()}'", line_no)
                        break
                    targets.append(t_ref)
                    node_map[t_ref["id"]] = doc.add_node(t_ref["id"], t_ref["label"], t_ref["shape"], t_ref["classes"], cur_group)
                    pos = t_ref["pos"]
                    while pos < len(st) and st[pos] in " \t":
                        pos += 1
                    if pos < len(st) and st[pos] == "&":
                        pos += 1
                        continue
                    break
                if not targets:
                    break
                for t_ref in targets:
                    doc.edges.append(MermaidEdge(
                        source=last_id,
                        target=t_ref["id"],
                        label=op["label"],
                        style=op["style"],
                        arrow_start=op["arrow_start"],
                        arrow_end=op["arrow_end"],
                        marker_end=op["marker_end"],
                    ))
                last_id = targets[-1]["id"]
                progressed = True
            # Any trailing unparsed junk is recorded as error
            tail = st[pos:].strip()
            if tail and not tail.startswith("%%"):
                doc.add_diag("WARNING", "MM-PARSE-12", f"Bỏ qua phần thừa chưa parse được: '{tail}'", line_no)


# ---------------------------------------------------------------------------
# Timeline parser
# ---------------------------------------------------------------------------

def _split_colon_outside_quotes(line: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    for ch in line:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in ('"', "'"):
            quote = ch
            buf.append(ch)
        elif ch == ":":
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf).strip())
    return parts


def _parse_timeline(doc: MermaidDocument, body: list[tuple[int, str]]) -> None:
    current_section = ""
    for line_no, raw_line in body:
        line = raw_line.strip()
        if not line:
            continue
        if re.match(r"^(?:accTitle|accDescr)\s*:", line):
            continue
        if line.lower().startswith("section "):
            current_section = _clean_label(line[len("section "):])
            continue
        if line.lower().startswith("title "):
            doc.title = _clean_label(line[len("title "):])
            continue
        parts = _split_colon_outside_quotes(line)
        if len(parts) < 2:
            doc.add_diag("ERROR", "MM-PARSE-20", f"Dòng timeline cần dạng '<mốc> : <sự kiện>': '{line}'", line_no)
            continue
        period = _clean_label(parts[0])
        events = [_clean_label(p) for p in parts[1:] if _clean_label(p)]
        if not period:
            if doc.timeline_sections:
                doc.timeline_sections[-1]["events"].extend(events)
            else:
                doc.add_diag("ERROR", "MM-PARSE-21", f"Thiếu mốc thời gian: '{line}'", line_no)
            continue
        if not events:
            doc.add_diag("WARNING", "MM-PARSE-22", f"Mốc '{period}' chưa có sự kiện mô tả.", line_no)
        doc.timeline_sections.append({
            "period": period,
            "events": events,
            "section": current_section,
        })


# ---------------------------------------------------------------------------
# QuadrantChart parser
# ---------------------------------------------------------------------------

def _parse_axis_def(rest: str) -> dict[str, str]:
    val = _clean_label(rest)
    for sep in ("-->", "→"):
        if sep in val:
            lo, hi = val.split(sep, 1)
            return {"low": _clean_label(lo), "high": _clean_label(hi), "title": ""}
    return {"low": "", "high": "", "title": val}


def _parse_quadrant(doc: MermaidDocument, body: list[tuple[int, str]]) -> None:
    q: dict[str, Any] = {
        "x_axis": {"low": "", "high": "", "title": ""},
        "y_axis": {"low": "", "high": "", "title": ""},
        "quadrant_names": {"1": "", "2": "", "3": "", "4": ""},
        "points": [],
        "classes_def": {},
    }
    for line_no, raw_line in body:
        line = raw_line.strip()
        if not line:
            continue
        if re.match(r"^(?:accTitle|accDescr)\s*:", line):
            continue
        if line.lower().startswith("title "):
            doc.title = _clean_label(line[len("title "):])
            continue
        if line.lower().startswith("x-axis"):
            q["x_axis"] = _parse_axis_def(line[len("x-axis"):])
            continue
        if line.lower().startswith("y-axis"):
            q["y_axis"] = _parse_axis_def(line[len("y-axis"):])
            continue
        m_qn = re.match(r"^quadrant-([1-4])\s+(.+)$", line, re.IGNORECASE)
        if m_qn:
            q["quadrant_names"][m_qn.group(1)] = _clean_label(m_qn.group(2))
            continue
        if line.startswith("classDef "):
            m_cd = re.match(r"^classDef\s+([A-Za-z_][\w\-]*)\s+(.+)$", line)
            if m_cd:
                props = _parse_style_props(m_cd.group(2))
                doc.classes_def[m_cd.group(1)] = props
                _check_forbidden_style(f"classDef '{m_cd.group(1)}'", props, doc, line_no)
            continue
        if line.startswith("class "):
            continue
        m_pt = re.match(r"^(.+?)\s*:\s*\[\s*([+-]?\d*\.?\d+)\s*,\s*([+-]?\d*\.?\d+)\s*\]\s*(?:::([A-Za-z_][\w\-]*))?\s*$", line)
        if m_pt:
            label = _clean_label(m_pt.group(1))
            x = _to_float(m_pt.group(2))
            y = _to_float(m_pt.group(3))
            if label and x is not None and y is not None:
                q["points"].append({
                    "label": label, "x": x, "y": y,
                    "classes": [m_pt.group(4)] if m_pt.group(4) else [],
                })
                continue
        doc.add_diag("WARNING", "MM-PARSE-30", f"Bỏ qua dòng quadrantChart chưa hỗ trợ: '{line}'", line_no)
    doc.quadrant = q


# ---------------------------------------------------------------------------
# XYChart parser
# ---------------------------------------------------------------------------

def _split_csv_items(raw: str) -> list[str]:
    s = raw.strip()
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1]
    items: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    for ch in s:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in ('"', "'"):
            quote = ch
            buf.append(ch)
        elif ch in (",", ";"):
            val = _clean_label("".join(buf))
            if val:
                items.append(val)
            buf = []
        else:
            buf.append(ch)
    val = _clean_label("".join(buf))
    if val:
        items.append(val)
    return items


def _parse_series_line(rest: str) -> tuple[str, list[float]]:
    """Parse 'bar [1, 2]' or 'bar "Series" [1, 2]'."""
    r = rest.strip()
    name = ""
    m_q = re.match(r'^"([^"]*)"\s*(.*)$', r) or re.match(r"^'([^']*)'\s*(.*)$", r)
    if m_q:
        name = m_q.group(1).strip()
        r = m_q.group(2).strip()
    if "[" in r and "]" in r:
        arr = r[r.find("[") + 1 : r.rfind("]")]
        vals = [v for v in (_to_float(x) for x in _split_csv_items(arr)) if v is not None]
    else:
        vals = [v for v in (_to_float(x) for x in _split_csv_items(r)) if v is not None]
    return name, vals


def _parse_xychart(doc: MermaidDocument, body: list[tuple[int, str]], orientation: str = "vertical") -> None:
    xc: dict[str, Any] = {
        "orientation": orientation,
        "title": "",
        "x_title": "",
        "x_labels": [],
        "y_title": "",
        "y_unit": "",
        "y_min": None,
        "y_max": None,
        "bar_series": [],
        "line_series": [],
    }
    for line_no, raw_line in body:
        line = raw_line.strip()
        if not line:
            continue
        if re.match(r"^(?:accTitle|accDescr)\s*:", line):
            continue
        if line.lower().startswith("title "):
            xc["title"] = _clean_label(line[len("title "):])
            doc.title = doc.title or xc["title"]
            continue
        if line.lower().startswith("x-axis"):
            rest = line[len("x-axis"):].strip()
            m_q = re.match(r'^"([^"]*)"\s*(.*)$', rest) or re.match(r"^'([^']*)'\s*(.*)$", rest)
            if m_q:
                xc["x_title"] = _clean_label(m_q.group(1))
                rest = m_q.group(2).strip()
            xc["x_labels"] = _split_csv_items(rest)
            continue
        if line.lower().startswith("y-axis"):
            rest = line[len("y-axis"):].strip()
            m_q = re.match(r'^"([^"]*)"\s*(.*)$', rest) or re.match(r"^'([^']*)'\s*(.*)$", rest)
            if m_q:
                ytitle = _clean_label(m_q.group(1))
                rest = m_q.group(2).strip()
            else:
                ytitle = ""
            m_rng = re.search(r"([+-]?\d*\.?\d+)\s*-->\s*([+-]?\d*\.?\d+)", rest)
            if m_rng:
                xc["y_min"] = _to_float(m_rng.group(1))
                xc["y_max"] = _to_float(m_rng.group(2))
            if not ytitle:
                # Remove range from raw rest to see if text title remains
                rem = re.sub(r"[+-]?\d*\.?\d+\s*-->\s*[+-]?\d*\.?\d+", "", rest).strip()
                ytitle = _clean_label(rem)
            title_part, unit = _extract_title_unit(ytitle)
            xc["y_title"] = title_part or ytitle
            xc["y_unit"] = unit
            continue
        if line.lower().startswith("bar "):
            sname, vals = _parse_series_line(line[4:])
            xc["bar_series"].append({"name": sname, "values": vals})
            continue
        if line.lower().startswith("line "):
            sname, vals = _parse_series_line(line[5:])
            xc["line_series"].append({"name": sname, "values": vals})
            if vals:
                doc.add_diag(
                    "WARNING",
                    "MM-UNSUPPORTED-LINE",
                    "xychart line series bị bỏ qua mặc định theo NO_EXTRAPOLATION (không vẽ đường xu hướng tự động).",
                    line_no,
                )
            continue
        doc.add_diag("WARNING", "MM-PARSE-40", f"Bỏ qua dòng xychart chưa hỗ trợ: '{line}'", line_no)
    doc.xychart = xc


# ---------------------------------------------------------------------------
# Public parser
# ---------------------------------------------------------------------------

def parse_mermaid(source: str) -> MermaidDocument:
    raw = str(source or "")
    lines = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    doc = MermaidDocument(diagram_type="unknown", raw_source=raw)

    idx = 0
    # 1. Frontmatter --- ... ---
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    if idx < len(lines) and lines[idx].strip() == "---":
        fm_end = None
        for j in range(idx + 1, len(lines)):
            if lines[j].strip() == "---":
                fm_end = j
                break
        if fm_end is not None:
            fm_text = "\n".join(lines[idx + 1 : fm_end])
            try:
                fm_data = yaml.safe_load(fm_text) or {}
                if isinstance(fm_data, dict):
                    cfg = fm_data.get("config") or {}
                    if isinstance(cfg, dict):
                        doc.config.update(cfg)
                        if isinstance(cfg.get("themeVariables"), dict):
                            doc.theme_variables.update(cfg["themeVariables"])
                    if fm_data.get("title"):
                        doc.title = str(fm_data["title"])
            except Exception as exc:
                doc.add_diag("WARNING", "MM-CONFIG-01", f"Không parse được frontmatter YAML: {exc}", idx + 1)
            idx = fm_end + 1
        else:
            doc.add_diag("ERROR", "MM-FRONTMATTER-01", "Thiếu dấu '---' đóng frontmatter.", idx + 1)

    # 2. Pre-scan directives, init blocks, accTitle/accDescr and body lines
    body: list[tuple[int, str]] = []
    header_found = False
    while idx < len(lines):
        line_no = idx + 1
        raw_line = lines[idx]
        line = raw_line.strip()
        idx += 1
        if not line:
            continue
        if re.match(r"^%%\{.*\}%%$", line):
            inner = line[3:-2].strip()
            if inner.lower().startswith("init:"):
                payload = inner[5:].strip()
                try:
                    cfg = json.loads(payload)
                    if isinstance(cfg, dict):
                        doc.config.update(cfg)
                        if isinstance(cfg.get("themeVariables"), dict):
                            doc.theme_variables.update(cfg["themeVariables"])
                except Exception:
                    doc.add_diag("WARNING", "MM-CONFIG-02", "Không parse được %%{init}%% JSON; bỏ qua.", line_no)
            continue
        if line.startswith("%%"):
            m_dir = re.match(r"^%%\s*(center|visual|unit|callout|title)\s*:\s*(.+)$", line, re.IGNORECASE)
            if m_dir:
                doc.directives[m_dir.group(1).lower()] = _clean_label(m_dir.group(2))
            continue
        m_acc = re.match(r"^(accTitle|accDescr)\s*:\s*(.+)$", line, re.IGNORECASE)
        if m_acc:
            if m_acc.group(1).lower() == "acctitle":
                doc.acc_title = _clean_label(m_acc.group(2))
            else:
                doc.acc_descr = _clean_label(m_acc.group(2))
            continue
        if not header_found:
            head = _strip_comment(line)
            m_head = re.match(r"^(flowchart|graph)\b\s*(TB|TD|BT|RL|LR)?\b", head, re.IGNORECASE)
            if m_head:
                doc.diagram_type = "flowchart"
                doc.direction = (m_head.group(2) or "TD").upper()
                if doc.direction == "TB":
                    doc.direction = "TD"
                header_found = True
                continue
            m_tl = re.match(r"^timeline\b", head, re.IGNORECASE)
            if m_tl:
                doc.diagram_type = "timeline"
                header_found = True
                continue
            m_qc = re.match(r"^quadrantChart\b", head, re.IGNORECASE)
            if m_qc:
                doc.diagram_type = "quadrantChart"
                header_found = True
                continue
            m_xc = re.match(r"^xychart-beta(?:\s+(horizontal))?\b", head, re.IGNORECASE)
            if m_xc:
                doc.diagram_type = "xychart-beta"
                doc.xychart = {"orientation": "horizontal" if m_xc.group(1) else "vertical"}
                header_found = True
                continue
            m_unsup = NODE_ID_RE.match(head)
            if m_unsup and m_unsup.group(0) in UNSUPPORTED_KNOWN_TYPES:
                doc.diagram_type = m_unsup.group(0)
                doc.add_diag(
                    "ERROR",
                    "MM-UNSUPPORTED-01",
                    f"Loại Mermaid '{doc.diagram_type}' chưa được slide diagram engine hỗ trợ (hỗ trợ: flowchart, timeline, quadrantChart, xychart-beta).",
                    line_no,
                )
                header_found = True
                continue
            if head and not head.startswith("%%"):
                doc.add_diag("ERROR", "MM-PARSE-01", f"Không nhận diện được loại sơ đồ Mermaid từ dòng: '{head}'", line_no)
                doc.diagram_type = "unknown"
                header_found = True
                continue
        body.append((line_no, _strip_comment(raw_line)))

    if not header_found:
        doc.add_diag("ERROR", "MM-PARSE-02", "Thiếu khai báo loại sơ đồ Mermaid (flowchart/timeline/quadrantChart/xychart-beta).", 1)
        return doc

    if doc.diagram_type == "flowchart":
        _parse_flowchart(doc, body)
    elif doc.diagram_type == "timeline":
        _parse_timeline(doc, body)
    elif doc.diagram_type == "quadrantChart":
        _parse_quadrant(doc, body)
    elif doc.diagram_type == "xychart-beta":
        # Preserve header orientation detected before body parsing
        orient = (doc.xychart or {}).get("orientation", "vertical")
        _parse_xychart(doc, body, orientation=orient)
    if doc.directives.get("title") and not doc.title:
        doc.title = doc.directives["title"]
    return doc


# ---------------------------------------------------------------------------
# Block extraction
# ---------------------------------------------------------------------------

def extract_mermaid_blocks_and_strip(text: str) -> tuple[list[str], str]:
    """Extract ```mermaid fenced blocks (or whole .mmd text) and return cleaned text."""
    src = str(text or "")
    blocks: list[str] = []
    pattern = re.compile(r"(```|~~~)\s*mermaid\s*\n(.*?)\n\1", re.IGNORECASE | re.DOTALL)
    for m in pattern.finditer(src):
        blk = m.group(2).strip()
        if blk:
            blocks.append(blk)
    if blocks:
        cleaned = pattern.sub("", src)
        return blocks, cleaned
    stripped = src.strip()
    if stripped and (MERMAID_START_RE.match(stripped) or stripped.startswith("%%{init:")):
        return [stripped], ""
    return [], src


# ---------------------------------------------------------------------------
# Graph classification & conversion helpers for planner
# ---------------------------------------------------------------------------

def classify_flowchart(doc: MermaidDocument) -> dict[str, Any]:
    node_ids = list(doc.nodes.keys())
    adj: dict[str, list[str]] = {nid: [] for nid in node_ids}
    indeg: dict[str, int] = {nid: 0 for nid in node_ids}
    outdeg: dict[str, int] = {nid: 0 for nid in node_ids}
    for e in doc.edges:
        if e.source in adj and e.target in adj:
            adj[e.source].append(e.target)
            outdeg[e.source] += 1
            indeg[e.target] += 1

    # Pure directed cycle covering all nodes (n >= 3, each indeg=outdeg=1)
    pure_cycle = False
    cycle_order: list[str] = []
    if len(node_ids) >= 3 and all(indeg[n] == 1 and outdeg[n] == 1 for n in node_ids) and len(doc.edges) == len(node_ids):
        start = node_ids[0]
        visited: list[str] = []
        cur = start
        seen: set[str] = set()
        while cur not in seen:
            seen.add(cur)
            visited.append(cur)
            nxt_list = adj.get(cur) or []
            if not nxt_list:
                break
            cur = nxt_list[0]
        if cur == start and len(visited) == len(node_ids):
            pure_cycle = True
            cycle_order = visited

    # Linear chain covering all nodes
    linear = False
    linear_order: list[str] = []
    if len(node_ids) >= 2 and len(doc.edges) == len(node_ids) - 1:
        starts = [n for n in node_ids if indeg[n] == 0]
        ends = [n for n in node_ids if outdeg[n] == 0]
        if len(starts) == 1 and len(ends) == 1 and all(indeg[n] <= 1 and outdeg[n] <= 1 for n in node_ids):
            cur = starts[0]
            order = [cur]
            while adj.get(cur):
                cur = adj[cur][0]
                order.append(cur)
            if len(order) == len(node_ids):
                linear = True
                linear_order = order

    isolated = len(doc.edges) == 0 and len(node_ids) >= 2
    has_cycle = bool(pure_cycle)
    # General cycle detection via DFS
    if not has_cycle:
        color: dict[str, int] = {n: 0 for n in node_ids}

        def _dfs(u: str) -> bool:
            color[u] = 1
            for v in adj.get(u, []):
                if color[v] == 1:
                    return True
                if color[v] == 0 and _dfs(v):
                    return True
            color[u] = 2
            return False

        for n in node_ids:
            if color[n] == 0 and _dfs(n):
                has_cycle = True
                break

    return {
        "node_count": len(node_ids),
        "edge_count": len(doc.edges),
        "pure_cycle": pure_cycle,
        "cycle_order": cycle_order,
        "linear": linear,
        "linear_order": linear_order,
        "isolated": isolated,
        "has_cycle": has_cycle,
    }


def document_to_flowchart_dict(doc: MermaidDocument) -> dict[str, Any]:
    return {
        "direction": doc.direction,
        "nodes": [n.to_dict() for n in doc.nodes.values()],
        "edges": [e.to_dict() for e in doc.edges],
        "groups": [copy.deepcopy(g) for g in doc.groups.values()],
        "mermaid_source": doc.raw_source.strip(),
    }


def document_to_matrix(doc: MermaidDocument) -> dict[str, Any]:
    q = doc.quadrant or {}
    x_axis = q.get("x_axis") or {}
    y_axis = q.get("y_axis") or {}
    qnames = q.get("quadrant_names") or {}
    # Mermaid quadrant numbering: 1=top-right, 2=top-left, 3=bottom-left, 4=bottom-right.
    # Slide matrix array order (row-major): 0=top-left, 1=top-right, 2=bottom-left, 3=bottom-right.
    mermaid_to_slide = {"1": 1, "2": 0, "3": 2, "4": 3}
    players: dict[int, list[str]] = {0: [], 1: [], 2: [], 3: []}
    for pt in q.get("points") or []:
        x = float(pt.get("x", 0.0))
        y = float(pt.get("y", 0.0))
        if y >= 0.5:
            qnum = "1" if x >= 0.5 else "2"
        else:
            qnum = "4" if x >= 0.5 else "3"
        idx = mermaid_to_slide[qnum]
        if pt.get("label"):
            players[idx].append(str(pt["label"]))
    slide_names = {
        0: qnames.get("2", ""),
        1: qnames.get("1", ""),
        2: qnames.get("3", ""),
        3: qnames.get("4", ""),
    }
    quadrants = [
        {"name": slide_names[i], "players": players[i], "highlight": False}
        for i in range(4)
    ]
    return {
        "quadrants": quadrants,
        "x_low": x_axis.get("low", ""),
        "x_high": x_axis.get("high", ""),
        "y_low": y_axis.get("low", ""),
        "y_high": y_axis.get("high", ""),
        "x_axis": x_axis.get("title", ""),
        "y_axis": y_axis.get("title", ""),
    }


def document_to_milestones(doc: MermaidDocument) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    for item in doc.timeline_sections or []:
        period = str(item.get("period") or "").strip()
        events = [str(e) for e in (item.get("events") or []) if str(e).strip()]
        section = str(item.get("section") or "").strip()
        if not period or not events:
            if period and section:
                result.append({"year": period, "name": section, "detail": ""})
            continue
        name = events[0]
        detail_parts = []
        if section:
            detail_parts.append(section)
        if len(events) > 1:
            detail_parts.extend(events[1:])
        result.append({
            "year": period,
            "name": name,
            "detail": "; ".join(detail_parts),
        })
    return result


# ---------------------------------------------------------------------------
# Canonical Mermaid emitters from slide drafts
# ---------------------------------------------------------------------------

def _q(s: str) -> str:
    cleaned = re.sub(r"\s+", " ", str(s or "")).strip().replace('"', "&quot;")
    return f'"{cleaned}"'


def emit_mermaid_from_draft(draft: dict[str, Any]) -> str:
    """Emit canonical Mermaid source for a structured diagram draft (round-trippable)."""
    layout = str(draft.get("layout") or "")
    title = str(draft.get("title") or "").strip()

    if layout in {"diagram_horizontal_bar", "diagram_vertical_bar"}:
        chart = draft.get("chart") or {}
        labels = [str(x) for x in (chart.get("labels") or [])]
        values = list(chart.get("values") or [])
        unit = str(chart.get("unit") or "").strip()
        if not labels or not values:
            return ""
        x_items = ", ".join(_q(lb) for lb in labels)
        y_title = _q(unit) if unit else _q("Value")
        ymax = float(chart.get("axis_max") or (max(float(v) for v in values) if values else 1.0))
        lines = ["xychart-beta"]
        if layout == "diagram_horizontal_bar":
            lines[0] = "xychart-beta horizontal"
        if title:
            lines.append(f"    title {_q(title)}")
        lines.append(f"    x-axis [{x_items}]")
        lines.append(f"    y-axis {y_title} 0 --> {ymax:g}")
        lines.append("    bar [" + ", ".join(f"{float(v):g}" for v in values) + "]")
        return "\n".join(lines)

    if layout == "diagram_timeline":
        ms = [m for m in (draft.get("milestones") or []) if isinstance(m, dict)]
        if not ms:
            return ""
        lines = ["timeline"]
        if title:
            lines.append(f"    title {_q(title)}")
        for m in ms:
            year = str(m.get("year") or "").strip()
            name = str(m.get("name") or "").strip()
            detail = str(m.get("detail") or "").strip()
            parts = [p.replace(":", " -") for p in [year, name, detail] if p]
            if parts:
                lines.append("    " + " : ".join(parts))
        return "\n".join(lines)

    if layout == "diagram_pipeline":
        stages = [s for s in (draft.get("stages") or draft.get("steps") or []) if isinstance(s, dict)]
        if not stages:
            return ""
        lines = ["%% visual: pipeline", "flowchart LR"]
        ids = [f"S{i + 1}" for i in range(len(stages))]
        for i, st in enumerate(stages):
            name = str(st.get("name") or "").strip()
            detail = str(st.get("detail") or "").strip()
            lbl = f"{name}: {detail}" if detail else name
            lines.append(f"    {ids[i]}[{_q(lbl)}]")
        if len(ids) > 1:
            lines.append("    " + " --> ".join(ids))
        return "\n".join(lines)

    if layout == "diagram_funnel":
        tiers = [t for t in (draft.get("funnel") or draft.get("tiers") or []) if isinstance(t, dict)]
        if not tiers:
            return ""
        lines = ["%% visual: funnel", "flowchart TD"]
        ids = [f"T{i + 1}" for i in range(len(tiers))]
        for i, t in enumerate(tiers):
            name = str(t.get("name") or "").strip()
            detail = str(t.get("detail") or "").strip()
            val = str(t.get("value") or "").strip()
            unit = str(t.get("unit") or "").strip()
            val_txt = f"{val} {unit}".strip() if unit and unit not in val else val
            lbl = f"{name}: {detail} — {val_txt}" if detail else f"{name}: {val_txt}"
            lines.append(f"    {ids[i]}[{_q(lbl)}]")
        if len(ids) > 1:
            lines.append("    " + " --> ".join(ids))
        return "\n".join(lines)

    if layout == "diagram_matrix":
        quads = [q for q in (draft.get("quadrants") or []) if isinstance(q, dict)]
        x_low = str(draft.get("x_low") or "").strip()
        x_high = str(draft.get("x_high") or "").strip()
        y_low = str(draft.get("y_low") or "").strip()
        y_high = str(draft.get("y_high") or "").strip()
        if not quads or not (x_low and x_high and y_low and y_high):
            return ""
        slide_to_mermaid_q = {0: "2", 1: "1", 2: "3", 3: "4"}
        lines = ["quadrantChart"]
        if title:
            lines.append(f"    title {title}")
        lines.append(f"    x-axis {x_low} --> {x_high}")
        lines.append(f"    y-axis {y_low} --> {y_high}")
        for qi in range(4):
            q = quads[qi] if qi < len(quads) else {}
            qn = str(q.get("name") or "").strip()
            if qn:
                lines.append(f"    quadrant-{slide_to_mermaid_q[qi]} {qn}")
        base_coords = {
            0: (0.22, 0.72),  # top-left
            1: (0.68, 0.72),  # top-right
            2: (0.22, 0.22),  # bottom-left
            3: (0.68, 0.22),  # bottom-right
        }
        for qi in range(4):
            q = quads[qi] if qi < len(quads) else {}
            pl = q.get("players") or []
            pl_list = pl if isinstance(pl, list) else [pl]
            bx, by = base_coords[qi]
            for k, name in enumerate(pl_list):
                if not str(name).strip():
                    continue
                x = min(0.95, max(0.05, bx + (k % 2) * 0.10))
                y = min(0.95, max(0.05, by + (k // 2) * 0.10))
                lines.append(f"    {str(name).strip()}: [{x:.2f}, {y:.2f}]")
        return "\n".join(lines)

    if layout == "diagram_flywheel":
        nodes = []
        for n in draft.get("flywheel_nodes") or []:
            lbl = n.get("label") if isinstance(n, dict) else str(n)
            if lbl:
                nodes.append(str(lbl))
        if not nodes:
            return ""
        lines = ["%% visual: flywheel"]
        center = str(draft.get("flywheel_center") or "").strip()
        if center:
            lines.append(f"%% center: {center}")
        lines.append("flowchart LR")
        ids = [f"F{i + 1}" for i in range(len(nodes))]
        for i, lbl in enumerate(nodes):
            lines.append(f"    {ids[i]}[{_q(lbl)}]")
        if len(ids) >= 2:
            lines.append("    " + " --> ".join(ids + [ids[0]]))
        return "\n".join(lines)

    if layout == "diagram_pillars":
        pillars = [p for p in (draft.get("pillars") or []) if isinstance(p, dict)]
        if not pillars:
            return ""
        lines = ["%% visual: pillars", "flowchart TD"]
        for i, p in enumerate(pillars):
            name = str(p.get("name") or "").strip()
            detail = str(p.get("detail") or "").strip()
            lbl = f"{name}: {detail}" if detail else name
            lines.append(f"    P{i + 1}[{_q(lbl)}]")
        return "\n".join(lines)

    if layout == "diagram_flowchart":
        fc = draft.get("flowchart") or {}
        if fc.get("mermaid_source"):
            return str(fc["mermaid_source"]).strip()
        direction = str(fc.get("direction") or "LR")
        lines = ["%% visual: flowchart", f"flowchart {direction}"]
        for n in fc.get("nodes") or []:
            if isinstance(n, dict):
                lines.append(f"    {n.get('id', 'N')}[{_q(str(n.get('label') or ''))}]")
        for e in fc.get("edges") or []:
            if isinstance(e, dict):
                lbl = f"|{e['label']}|" if e.get("label") else ""
                lines.append(f"    {e['source']} -->{lbl} {e['target']}")
        return "\n".join(lines)

    return ""


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="Parse Mermaid diagram source into typed AST + diagnostics.")
    parser.add_argument("--parse", default="", help="Path to .mmd/.md file to parse and print JSON AST.")
    parser.add_argument("--check", default="", help="Path to .mmd/.md file; exits 2 on ERROR diagnostics.")
    parser.add_argument("--text", default="", help="Inline Mermaid source text to parse.")
    args = parser.parse_args()

    source = args.text
    if args.parse or args.check:
        p = Path(args.parse or args.check)
        text = p.read_text(encoding="utf-8")
        blocks, _ = extract_mermaid_blocks_and_strip(text)
        source = blocks[0] if blocks else text

    doc = parse_mermaid(source)
    data = doc.to_dict()
    if args.parse or args.text:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        errs = [d for d in doc.diagnostics if d.severity == "ERROR"]
        print(json.dumps({
            "diagram_type": doc.diagram_type,
            "nodes": len(doc.nodes),
            "edges": len(doc.edges),
            "diagnostics": data["diagnostics"],
            "errors": len(errs),
        }, ensure_ascii=False, indent=2))
        if errs:
            sys.exit(2)


if __name__ == "__main__":
    main()

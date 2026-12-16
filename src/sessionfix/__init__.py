"""sessionfix - agent session tenant isolation breach detector.

Zero dependency. Distinct detector; shared evidence-first report core.
Every finding carries source, line, rule id and a truncated raw evidence line.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ._core import (SEVERITIES, SEV_ORDER, Finding, Report, Rule, build_report,
                    make, passes, render_json, render_text)

RULES: tuple[Rule, ...] = (
    Rule("SF001", 'cross-tenant memory read', "critical", 'session accessed a memory tagged for another tenant'),
    Rule("SF002", 'tenant tag missing', "high", 'message has no tenant tag'),
    Rule("SF003", 'tenant tag changed mid-session', "high", 'same session id appears under two tenants'),
    Rule("SF004", 'unscoped tool result', "medium", 'tool result written without tenant scope'),
)
RULE_BY_ID = {r.id: r for r in RULES}


from collections import defaultdict


def audit_text(text: str, source: str = "sessions.jsonl") -> Report:
    findings = []
    session_tenant = defaultdict(set)
    for i, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            continue
        try:
            ev = json.loads(raw)
        except (ValueError, TypeError):
            continue
        if not isinstance(ev, dict):
            continue
        sid = str(ev.get("sid", ""))
        tenant = str(ev.get("tenant", "") or "")
        if not tenant:
            findings.append(make(RULE_BY_ID, source, i, "SF002", f"sid={sid} tenant=missing"))
        if sid:
            session_tenant[sid].add(tenant)
        rt = str(ev.get("result_tenant", "") or "")
        if ev.get("event") == "tool" and tenant and rt and rt != tenant:
            findings.append(make(RULE_BY_ID, source, i, "SF001",
                                 f"tenant={tenant} memory@tenant={rt}"))
        if ev.get("event") == "tool" and not rt and ev.get("tool") in ("search", "memory.read", "fetch"):
            findings.append(make(RULE_BY_ID, source, i, "SF004", f"sid={sid} tool result unscoped"))
    for sid, tenants in session_tenant.items():
        if len(tenants - {""}) > 1:
            findings.append(make(RULE_BY_ID, source, 1, "SF003",
                                 f"sid={sid} tenants={sorted(tenants)}"))
    return build_report(findings, scanned=len(text.splitlines()))


def audit_file(path, *extra):
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        report = Report()
        report.errors.append(str(exc))
        return report
    return audit_text(text, path.replace("\\", "/").split("/")[-1], *extra)

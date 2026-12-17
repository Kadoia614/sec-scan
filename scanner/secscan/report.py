from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_manifest(output_dir: Path, manifest: dict[str, Any]) -> Path:
    path = output_dir / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def write_summary(output_dir: Path, manifest: dict[str, Any]) -> Path:
    target = manifest.get('target') or {}
    subject = target.get('url') or manifest.get('repository') or manifest.get('image') or 'unspecified'
    lines = [
        "# SecScan defensive scan summary",
        "",
        f"- Subject: `{subject}`",
        f"- Profile: `{manifest['profile']}`",
        f"- Started: `{manifest['started_at']}`",
        f"- Finished: `{manifest['finished_at']}`",
        "- Authorization: explicitly acknowledged by the operator",
        "",
        "## Tool execution",
        "",
        "| Tool | Status | Exit code | Raw result |",
        "|---|---|---:|---|",
    ]
    for result in manifest["results"]:
        raw = result.get("output") or "—"
        raw_link = f"[{Path(raw).name}]({Path(raw).name})" if raw != "—" else raw
        exit_code = result.get("exit_code")
        lines.append(f"| {result['tool']} | {result['status']} | {exit_code if exit_code is not None else '—'} | {raw_link} |")
    counts: dict[str, int] = {}
    for finding in manifest.get('findings', []):
        severity = finding.get('severity', 'unknown')
        counts[severity] = counts.get(severity, 0) + 1
    lines.extend(
        [
            "",
            "## Candidate findings",
            "",
            f"Total: **{sum(counts.values())}** — " + ", ".join(f"{key}: {value}" for key, value in counts.items()),
            "",
            "> Raw scanner output is evidence, not a confirmed vulnerability. Review and reproduce findings before",
            "> adding them to a client report or remediation backlog.",
            "",
        ]
    )
    path = output_dir / "summary.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path

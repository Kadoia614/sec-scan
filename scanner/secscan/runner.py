from __future__ import annotations

import datetime as dt
import shutil
import subprocess
from pathlib import Path
from typing import Iterable

from .policy import ValidatedTarget
from .report import write_manifest, write_summary
from .tools import TOOL_SPECS, build_command


def _find_executable(candidates: Iterable[str]) -> str | None:
    for candidate in candidates:
        resolved = shutil.which(candidate)
        if resolved:
            return resolved
    return None


def _timestamp() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def run_scan(
    target: ValidatedTarget,
    tools: tuple[str, ...],
    output_root: Path,
    *,
    profile: str,
    dry_run: bool,
    strict_tools: bool,
    wordlist: str,
) -> tuple[Path, dict]:
    run_name = dt.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + target.hostname.replace(":", "_")
    output_dir = output_root.resolve() / run_name
    output_dir.mkdir(parents=True, exist_ok=False)

    manifest = {
        "schema_version": 1,
        "target": {
            "url": target.url,
            "hostname": target.hostname,
            "port": target.port,
            "resolved_addresses": list(target.resolved_addresses),
        },
        "profile": profile,
        "dry_run": dry_run,
        "started_at": _timestamp(),
        "finished_at": None,
        "results": [],
    }

    missing = []
    for tool in tools:
        spec = TOOL_SPECS[tool]
        if tool == "testssl" and not target.url.startswith("https://"):
            manifest["results"].append(
                {"tool": tool, "status": "not_applicable", "exit_code": None, "output": None, "command": None}
            )
            continue
        executable = _find_executable(spec.executables)
        if executable is None:
            missing.append(tool)
            if not dry_run:
                manifest["results"].append(
                    {"tool": tool, "status": "missing", "exit_code": None, "output": None, "command": None}
                )
                continue
            executable = spec.executables[0]

        command, raw_output = build_command(tool, executable, target, output_dir, wordlist=wordlist)
        result = {
            "tool": tool,
            "status": "planned" if dry_run else "running",
            "exit_code": None,
            "output": str(raw_output),
            "command": command,
            "executable_available": tool not in missing,
        }
        manifest["results"].append(result)
        if dry_run:
            continue

        log_path = output_dir / f"{tool}.log"
        try:
            completed = subprocess.run(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=spec.timeout_seconds,
                check=False,
            )
            log_path.write_text(completed.stdout, encoding="utf-8")
            result["exit_code"] = completed.returncode
            result["status"] = "completed" if completed.returncode == 0 else "failed"
            result["log"] = str(log_path)
        except subprocess.TimeoutExpired as exc:
            output = exc.stdout or ""
            if isinstance(output, bytes):
                output = output.decode("utf-8", errors="replace")
            log_path.write_text(output, encoding="utf-8")
            result["status"] = "timeout"
            result["log"] = str(log_path)

    manifest["finished_at"] = _timestamp()
    write_manifest(output_dir, manifest)
    write_summary(output_dir, manifest)

    if strict_tools and missing:
        raise RuntimeError("required tools are missing: " + ", ".join(missing))
    return output_dir, manifest

from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
from pathlib import Path
from typing import Iterable

from .normalize import normalize_tool, write_sarif
from .policy import ValidatedTarget
from .report import write_manifest, write_summary
from .tools import TOOL_SPECS, build_command, tool_is_applicable


def _find_executable(candidates: Iterable[str]) -> str | None:
    for candidate in candidates:
        resolved = shutil.which(candidate)
        if resolved:
            return resolved
    return None


def _timestamp() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace('+00:00', 'Z')


def run_scan(
    target: ValidatedTarget | None,
    tools: tuple[str, ...],
    output_root: Path,
    *,
    profile: str,
    dry_run: bool,
    strict_tools: bool,
    wordlist: str,
    repository: Path | None = None,
    image: str | None = None,
    image_archive: Path | None = None,
    api_spec: Path | None = None,
    active_scan: bool = False,
) -> tuple[Path, dict]:
    repository = repository.resolve() if repository else None
    identifier = target.hostname if target else (repository.name if repository else str(image or 'scan'))
    safe_identifier = ''.join(char if char.isalnum() or char in '._-' else '_' for char in identifier)[:80]
    run_name = dt.datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + safe_identifier
    output_dir = output_root.resolve() / run_name
    output_dir.mkdir(parents=True, exist_ok=False)

    manifest = {
        'schema_version': 2,
        'target': ({'url': target.url, 'hostname': target.hostname, 'port': target.port,
                    'resolved_addresses': list(target.resolved_addresses)} if target else None),
        'repository': str(repository) if repository else None,
        'image': image,
        'profile': profile, 'active_scan': active_scan, 'dry_run': dry_run,
        'started_at': _timestamp(), 'finished_at': None, 'results': [], 'findings': [],
    }
    missing = []
    for tool in tools:
        spec = TOOL_SPECS[tool]
        if not tool_is_applicable(tool, target=target, repository=repository, image=image or image_archive):
            manifest['results'].append({'tool': tool, 'status': 'not_applicable', 'exit_code': None,
                                        'output': None, 'command': None, 'finding_count': 0})
            continue
        if tool == 'testssl' and not target.url.startswith('https://'):
            manifest['results'].append({'tool': tool, 'status': 'not_applicable', 'exit_code': None,
                                        'output': None, 'command': None, 'finding_count': 0})
            continue
        executable = _find_executable(spec.executables)
        if executable is None:
            missing.append(tool)
            if not dry_run:
                manifest['results'].append({'tool': tool, 'status': 'missing', 'exit_code': None,
                                            'output': None, 'command': None, 'finding_count': 0})
                continue
            executable = spec.executables[0]
        command, raw_output = build_command(
            tool, executable, target, output_dir, wordlist=wordlist, repository=repository,
            image=image, image_archive=image_archive, api_spec=api_spec, active_scan=active_scan,
        )
        result = {'tool': tool, 'status': 'planned' if dry_run else 'running', 'exit_code': None,
                  'output': str(raw_output), 'command': command, 'executable_available': tool not in missing,
                  'finding_count': 0}
        manifest['results'].append(result)
        if dry_run:
            continue
        log_path = output_dir / f'{tool}.log'
        try:
            completed = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                timeout=spec.timeout_seconds, check=False)
            log_path.write_text(completed.stdout, encoding='utf-8')
            result['exit_code'] = completed.returncode
            accepted = completed.returncode == 0 or completed.returncode in spec.finding_exit_codes
            result['status'] = 'completed' if accepted else 'failed'
            result['log'] = str(log_path)
            findings = normalize_tool(tool, raw_output)
            result['finding_count'] = len(findings)
            manifest['findings'].extend(findings)
        except subprocess.TimeoutExpired as exc:
            output = exc.stdout or ''
            if isinstance(output, bytes): output = output.decode('utf-8', errors='replace')
            log_path.write_text(output, encoding='utf-8')
            result['status'], result['log'] = 'timeout', str(log_path)

    # Deduplicate exact tool/rule/location fingerprints while preserving cross-tool corroboration.
    manifest['findings'] = list({item['fingerprint']: item for item in manifest['findings']}.values())
    normalized = output_dir / 'findings.json'
    normalized.write_text(json.dumps(manifest['findings'], indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    write_sarif(manifest['findings'], output_dir / 'findings.sarif')
    manifest['finished_at'] = _timestamp()
    write_manifest(output_dir, manifest)
    write_summary(output_dir, manifest)
    if strict_tools and missing:
        raise RuntimeError('required tools are missing: ' + ', '.join(missing))
    return output_dir, manifest

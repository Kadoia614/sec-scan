from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .policy import ValidatedTarget


@dataclass(frozen=True)
class ToolSpec:
    name: str
    executables: tuple[str, ...]
    timeout_seconds: int
    description: str
    input_kind: str = 'url'
    finding_exit_codes: tuple[int, ...] = ()


TOOL_SPECS = {
    'httpx': ToolSpec('httpx', ('httpx',), 300, 'HTTP fingerprint and technology detection'),
    'testssl': ToolSpec('testssl', ('testssl.sh', 'testssl'), 900, 'TLS configuration review'),
    'nikto': ToolSpec('nikto', ('nikto',), 900, 'Conservative web misconfiguration checks'),
    'dirb': ToolSpec('dirb', ('dirb',), 900, 'Rate-limited content discovery without recursion'),
    'nuclei': ToolSpec('nuclei', ('nuclei',), 900, 'Template checks excluding intrusive and DoS tags'),
    'nmap': ToolSpec('nmap', ('nmap',), 600, 'TCP connect scan of the 100 most common ports'),
    'zap': ToolSpec('zap', ('zap.sh', 'zap-baseline.py'), 1800, 'OWASP ZAP crawl and passive analysis', finding_exit_codes=(1, 2)),
    'semgrep': ToolSpec('semgrep', ('semgrep',), 1800, 'Static analysis with security and OWASP rules', 'repository'),
    'gitleaks': ToolSpec('gitleaks', ('gitleaks',), 1800, 'Redacted secret detection in files and Git history', 'repository', (1,)),
    'trivy-repository': ToolSpec('trivy-repository', ('trivy',), 1800, 'Dependency, secret, license, and misconfiguration scan', 'repository'),
    'trivy-image': ToolSpec('trivy-image', ('trivy',), 1800, 'Container image vulnerability and secret scan', 'image'),
}


PROFILES = {
    'quick': ('httpx', 'testssl'),
    'web': ('httpx', 'testssl', 'nikto', 'dirb', 'nuclei', 'zap'),
    'api': ('nuclei', 'zap'),
    'repository': ('semgrep', 'gitleaks', 'trivy-repository'),
    'container': ('trivy-image',),
    'full': tuple(TOOL_SPECS),
}


def smart_tools(*, target=None, repository=None, image=None, api_spec=None) -> tuple[str, ...]:
    selected: list[str] = []
    if target:
        selected.extend(PROFILES['web'])
    if api_spec:
        selected.extend(PROFILES['api'])
    if repository:
        selected.extend(PROFILES['repository'])
    if image:
        selected.extend(PROFILES['container'])
    return tuple(dict.fromkeys(selected))


def tool_is_applicable(tool: str, *, target, repository, image) -> bool:
    kind = TOOL_SPECS[tool].input_kind
    return (kind == 'url' and target is not None) or (kind == 'repository' and repository is not None) or (kind == 'image' and image is not None)


def build_command(
    tool: str,
    executable: str,
    target: ValidatedTarget | None,
    output_dir: Path,
    *,
    wordlist: str,
    repository: Path | None = None,
    image: str | None = None,
    image_archive: Path | None = None,
    api_spec: Path | None = None,
    active_scan: bool = False,
    zap_plan: Path | None = None,
) -> tuple[list[str], Path]:
    if tool == 'httpx':
        output = output_dir / 'httpx.jsonl'
        return [executable, '-u', target.url, '-json', '-o', str(output), '-status-code', '-title',
                '-tech-detect', '-web-server', '-rate-limit', '5', '-threads', '2', '-timeout', '8',
                '-retries', '1', '-silent'], output
    if tool == 'testssl':
        output = output_dir / 'testssl.json'
        return [executable, '--quiet', '--warnings', 'batch', '--ids-friendly', '--connect-timeout', '5',
                '--openssl-timeout', '5', '--jsonfile', str(output), target.url], output
    if tool == 'nikto':
        output = output_dir / 'nikto.json'
        return [executable, '-h', target.url, '-Format', 'json', '-output', str(output), '-Tuning', '123b',
                '-Pause', '1', '-maxtime', '10m', '-nointeractive'], output
    if tool == 'dirb':
        output = output_dir / 'dirb.txt'
        return [executable, target.url, wordlist, '-o', str(output), '-S', '-r', '-z', '200'], output
    if tool == 'nuclei':
        output = output_dir / 'nuclei.jsonl'
        return [executable, '-u', target.url, '-jsonl', '-o', str(output), '-severity',
                'info,low,medium,high,critical', '-rate-limit', '5', '-concurrency', '2', '-bulk-size', '2',
                '-timeout', '8', '-retries', '1', '-exclude-tags', 'dos,fuzz,intrusive,bruteforce',
                '-no-interactsh', '-disable-update-check', '-templates', '/opt/nuclei-templates'], output
    if tool == 'nmap':
        output = output_dir / 'nmap.xml'
        return [executable, '-sT', '-sV', '--version-light', '-T3', '--top-ports', '100', '--max-rate',
                '50', '--host-timeout', '5m', '-oX', str(output), target.hostname], output
    if tool == 'zap':
        output = output_dir / 'zap.json'
        if zap_plan:
            return [executable, '-cmd', '-autorun', str(zap_plan)], output
        base = Path(executable).parent
        runner = str(base / ('zap-full-scan.py' if active_scan else 'zap-baseline.py')) if Path(executable).name == 'zap.sh' else (
            str(Path(executable).with_name('zap-full-scan.py')) if active_scan else executable
        )
        command = [runner, '-t', target.url, '-J', str(output), '-r', str(output_dir / 'zap.html'), '-T', '20']
        if api_spec:
            runner = str(Path(executable).with_name('zap-api-scan.py'))
            command = [runner, '-t', str(api_spec), '-f', 'openapi', '-J', str(output), '-r', str(output_dir / 'zap.html')]
        return command, output
    if tool == 'semgrep':
        output = output_dir / 'semgrep.json'
        return [executable, 'scan', '--config', 'p/default', '--config', 'p/security-audit', '--metrics', 'off',
                '--jobs', '2', '--timeout', '10', '--max-target-bytes', '1000000', '--json', '--output',
                str(output), str(repository)], output
    if tool == 'gitleaks':
        output = output_dir / 'gitleaks.json'
        mode = 'git' if (repository / '.git').exists() else 'dir'
        return [executable, mode, '--redact=100', '--no-banner', '--no-color', '--report-format', 'json',
                '--report-path', str(output), '--timeout', '1200', str(repository)], output
    if tool == 'trivy-repository':
        output = output_dir / 'trivy-repository.json'
        return [executable, 'fs', '--scanners', 'vuln,misconfig,secret,license', '--format', 'json', '--output',
                str(output), '--timeout', '20m', '--parallel', '2', str(repository)], output
    if tool == 'trivy-image':
        output = output_dir / 'trivy-image.json'
        command = [executable, 'image', '--scanners', 'vuln,misconfig,secret', '--format', 'json', '--output',
                   str(output), '--timeout', '20m', '--parallel', '2']
        command.extend(['--input', str(image_archive)] if image_archive else [str(image)])
        return command, output
    raise KeyError(f'unknown tool: {tool}')

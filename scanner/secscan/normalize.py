from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


SEVERITY = {'critical': 'critical', 'high': 'high', 'error': 'high', 'medium': 'medium',
            'moderate': 'medium', 'warning': 'medium', 'low': 'low', 'info': 'info',
            'informational': 'info', 'note': 'info'}


def _severity(value: Any) -> str:
    text = str(value or '').lower().split()[0].rstrip('():') if value else ''
    return SEVERITY.get(text, 'unknown')


def _finding(tool, rule_id, title, severity, location, **extra):
    canonical = json.dumps({'tool': tool, 'rule': rule_id or '', 'location': location or {}},
                           sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return {
        'tool': tool, 'rule_id': str(rule_id or ''), 'title': str(title or rule_id or 'Finding'),
        'severity': _severity(severity), 'confidence': extra.get('confidence', 'medium'),
        'location': location or {}, 'description': extra.get('description', ''),
        'recommendation': extra.get('recommendation', ''), 'identifiers': extra.get('identifiers', {}),
        'references': extra.get('references', []), 'evidence': extra.get('evidence', {}),
        'fingerprint': hashlib.sha256(canonical.encode('utf-8')).hexdigest(),
    }


def _load(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None


def normalize_semgrep(path):
    findings = []
    for result in (_load(path) or {}).get('results', []):
        extra, start = result.get('extra') or {}, result.get('start') or {}
        meta = extra.get('metadata') or {}
        refs = meta.get('references') or []
        if isinstance(refs, str): refs = [refs]
        findings.append(_finding('semgrep', result.get('check_id'), extra.get('message'), extra.get('severity'),
            {'path': result.get('path'), 'line': start.get('line'), 'column': start.get('col')},
            confidence=str(meta.get('confidence', 'medium')).lower(),
            identifiers={'cwe': meta.get('cwe'), 'owasp': meta.get('owasp')}, references=refs,
            evidence={'lines': (extra.get('lines') or '')[:2000]}))
    return findings


def normalize_gitleaks(path):
    findings = []
    for result in _load(path) or []:
        findings.append(_finding('gitleaks', result.get('RuleID'), result.get('Description'), 'high',
            {'path': result.get('File'), 'line': result.get('StartLine'), 'commit': result.get('Commit')},
            evidence={'fingerprint': result.get('Fingerprint'), 'redacted': True}))
    return findings


def normalize_trivy(path, tool):
    findings = []
    for result in (_load(path) or {}).get('Results') or []:
        target = result.get('Target')
        for vuln in result.get('Vulnerabilities') or []:
            rule = vuln.get('VulnerabilityID')
            findings.append(_finding(tool, rule, vuln.get('Title') or rule, vuln.get('Severity'),
                {'path': target, 'package': vuln.get('PkgName'), 'installed_version': vuln.get('InstalledVersion')},
                description=vuln.get('Description') or '',
                recommendation=('Upgrade to ' + vuln['FixedVersion']) if vuln.get('FixedVersion') else '',
                identifiers={'cve': rule, 'cvss': vuln.get('CVSS')}, references=vuln.get('References') or []))
        for item in result.get('Misconfigurations') or []:
            findings.append(_finding(tool, item.get('ID'), item.get('Title'), item.get('Severity'),
                {'path': target, 'line': (item.get('CauseMetadata') or {}).get('StartLine')},
                description=item.get('Description') or '', recommendation=item.get('Resolution') or '',
                identifiers={'type': item.get('Type')}, references=item.get('References') or []))
        for secret in result.get('Secrets') or []:
            findings.append(_finding(tool, secret.get('RuleID'), secret.get('Title'), 'high',
                {'path': target, 'line': secret.get('StartLine')},
                evidence={'redacted': True, 'category': secret.get('Category')}))
    return findings


def normalize_zap(path):
    findings = []
    for site in (_load(path) or {}).get('site') or []:
        for alert in site.get('alerts') or []:
            for instance in alert.get('instances') or [{}]:
                findings.append(_finding('zap', alert.get('pluginid'), alert.get('alert'), alert.get('riskdesc'),
                    {'url': instance.get('uri') or site.get('@name'), 'method': instance.get('method'),
                     'parameter': instance.get('param')}, description=alert.get('desc') or '',
                    recommendation=alert.get('solution') or '',
                    identifiers={'cwe': alert.get('cweid'), 'wasc': alert.get('wascid')},
                    references=[line for line in (alert.get('reference') or '').splitlines() if line],
                    evidence={'evidence': (instance.get('evidence') or '')[:1000],
                              'attack': (instance.get('attack') or '')[:1000]}))
    return findings


def normalize_nuclei(path):
    findings = []
    try: lines = path.read_text(encoding='utf-8').splitlines()
    except OSError: return findings
    for line in lines:
        try: result = json.loads(line)
        except json.JSONDecodeError: continue
        info = result.get('info') or {}
        refs = info.get('reference') or []
        if isinstance(refs, str): refs = [refs]
        findings.append(_finding('nuclei', result.get('template-id'), info.get('name'), info.get('severity'),
            {'url': result.get('matched-at') or result.get('host')}, description=info.get('description') or '',
            recommendation=info.get('remediation') or '', references=refs,
            identifiers={'classification': info.get('classification')},
            evidence={'matcher': result.get('matcher-name')}))
    return findings


NORMALIZERS = {'semgrep': normalize_semgrep, 'gitleaks': normalize_gitleaks,
               'zap': normalize_zap, 'nuclei': normalize_nuclei}


def normalize_tool(tool: str, path: Path):
    if tool.startswith('trivy-'):
        return normalize_trivy(path, tool)
    normalizer = NORMALIZERS.get(tool)
    return normalizer(path) if normalizer and path.exists() else []


def write_sarif(findings, path: Path):
    rules, results = {}, []
    levels = {'critical': 'error', 'high': 'error', 'medium': 'warning', 'low': 'note',
              'info': 'note', 'unknown': 'none'}
    for item in findings:
        rule_id = f"{item['tool']}/{item['rule_id'] or 'finding'}"
        rules.setdefault(rule_id, {'id': rule_id, 'shortDescription': {'text': item['title']}})
        location = item.get('location') or {}
        uri = location.get('path') or location.get('url') or location.get('image') or 'unknown'
        physical = {'artifactLocation': {'uri': str(uri)}}
        if location.get('line'):
            physical['region'] = {'startLine': int(location['line'])}
        results.append({'ruleId': rule_id, 'level': levels[item['severity']],
                        'message': {'text': item.get('description') or item['title']},
                        'locations': [{'physicalLocation': physical}],
                        'fingerprints': {'secscan/v1': item['fingerprint']}})
    payload = {'version': '2.1.0', '$schema': 'https://json.schemastore.org/sarif-2.1.0.json',
               'runs': [{'tool': {'driver': {'name': 'SecScan', 'rules': list(rules.values())}},
                         'results': results}]}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

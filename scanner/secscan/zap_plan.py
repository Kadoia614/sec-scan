from __future__ import annotations

import os
import re
from pathlib import Path
from urllib.parse import urlsplit

import yaml


def _context(target_url, auth):
    parsed = urlsplit(target_url)
    base = f'{parsed.scheme}://{parsed.netloc}'
    context = {'name': 'SecScan', 'urls': [base],
               'includePaths': [re.escape(base) + '.*'], 'excludePaths': []}
    auth_type = (auth or {}).get('type', 'none')
    user = None
    if auth_type in ('bearer', 'cookie'):
        context['authentication'] = {'method': 'manual'}
    elif auth_type in ('basic', 'ntlm'):
        context['authentication'] = {'method': 'http', 'parameters': {
            'hostname': parsed.hostname, 'port': parsed.port or (443 if parsed.scheme == 'https' else 80),
            'realm': auth.get('realm', ''),
        }}
        context['sessionManagement'] = {'method': 'httpAuth'}
        context['users'] = [{'name': 'SecScan user', 'credentials': {
            'username': '${SECSCAN_ZAP_USERNAME}', 'password': '${SECSCAN_ZAP_PASSWORD}',
            'domain': auth.get('domain', ''),
        }}]
        user = 'SecScan user'
    elif auth_type in ('browser', 'form'):
        context['authentication'] = {'method': 'browser', 'parameters': {
            'loginPageUrl': auth.get('login_url') or target_url,
            'browserId': 'firefox-headless',
        }, 'verification': {'method': 'autodetect'}}
        context['sessionManagement'] = {'method': 'autodetect'}
        context['users'] = [{'name': 'SecScan user', 'credentials': {
            'username': '${SECSCAN_ZAP_USERNAME}', 'password': '${SECSCAN_ZAP_PASSWORD}',
            'totp': '${SECSCAN_ZAP_TOTP}',
        }}]
        user = 'SecScan user'
    elif auth_type == 'oauth2':
        context['authentication'] = {'method': 'oauth2', 'parameters': {
            'grantType': auth.get('grant_type', 'client_credentials'),
            'tokenEndpoint': auth.get('token_endpoint', ''),
            'clientId': '${SECSCAN_ZAP_USERNAME}', 'clientSecret': '${SECSCAN_ZAP_PASSWORD}',
            'clientAuthMethod': auth.get('client_auth_method', 'client_secret_basic'),
        }, 'verification': {'method': 'response', 'loggedInRegex': auth.get('logged_in_regex', r'\Q 200 OK\E')}}
        context['sessionManagement'] = {'method': 'headers', 'parameters': {
            'Authorization': 'Bearer {%json:access_token%}',
        }}
        context['users'] = [{'name': 'SecScan user', 'credentials': {}}]
        user = 'SecScan user'
    elif auth_type in ('script', 'client-certificate'):
        # These advanced configurations are supplied as a validated context fragment by admins.
        advanced = auth.get('context')
        if not isinstance(advanced, dict):
            raise ValueError(f'{auth_type} authentication requires an administrator context configuration')
        unsupported = set(advanced) - {'authentication', 'sessionManagement', 'users'}
        if unsupported:
            raise ValueError('Administrator authentication context may only configure authentication, sessionManagement, and users')
        context.update(advanced)
        user = auth.get('user')
    else:
        context['authentication'] = {'method': 'manual'}
    return context, user


def build_zap_plan(target_url: str, output_dir: Path, *, auth=None, active=False,
                   api_spec: Path | None = None) -> tuple[Path, dict[str, str]]:
    context, user = _context(target_url, auth or {})
    common = {'context': 'SecScan', 'url': target_url}
    if user:
        common['user'] = user
    jobs = []
    if api_spec:
        jobs.append({'type': 'openapi', 'parameters': {'apiFile': str(api_spec), 'context': 'SecScan'}})
    else:
        jobs.extend([
            {'type': 'spider', 'parameters': {**common, 'maxDuration': 10, 'maxDepth': 8,
                                               'maxChildren': 100}},
            {'type': 'passiveScan-wait', 'parameters': {'maxDuration': 10}},
            {'type': 'spiderClient', 'parameters': {**common, 'maxDuration': 10, 'maxCrawlDepth': 8}},
        ])
    jobs.append({'type': 'passiveScan-wait', 'parameters': {'maxDuration': 10}})
    if active:
        jobs.extend([
            {'type': 'activeScan-config', 'parameters': {'maxScanDurationInMins': 20,
                                                          'maxRuleDurationInMins': 5,
                                                          'threadPerHost': 2}},
            {'type': 'activeScan', 'parameters': {**common, 'policy': 'Default Policy'}},
        ])
    jobs.extend([
        {'type': 'report', 'parameters': {'template': 'traditional-json',
            'reportDir': str(output_dir), 'reportFile': 'zap.json'}},
        {'type': 'report', 'parameters': {'template': 'modern',
            'reportDir': str(output_dir), 'reportFile': 'zap.html'}},
    ])
    plan = {'env': {'contexts': [context], 'parameters': {'failOnError': True,
             'failOnWarning': False, 'progressToStdout': True}}, 'jobs': jobs}
    path = output_dir / 'zap-plan.yaml'
    path.write_text(yaml.safe_dump(plan, sort_keys=False), encoding='utf-8')
    env = {
        'SECSCAN_ZAP_USERNAME': str((auth or {}).get('username', '')),
        'SECSCAN_ZAP_PASSWORD': str((auth or {}).get('password', '')),
        'SECSCAN_ZAP_TOKEN': str((auth or {}).get('token', '')),
        'SECSCAN_ZAP_COOKIE': str((auth or {}).get('cookie', '')),
        'SECSCAN_ZAP_TOTP': str((auth or {}).get('totp', '')),
    }
    auth_type = (auth or {}).get('type', 'none')
    if auth_type in ('bearer', 'cookie'):
        env['ZAP_AUTH_HEADER'] = 'Authorization' if auth_type == 'bearer' else 'Cookie'
        env['ZAP_AUTH_HEADER_VALUE'] = (
            f"Bearer {(auth or {}).get('token', '')}" if auth_type == 'bearer'
            else str((auth or {}).get('cookie', ''))
        )
        env['ZAP_AUTH_HEADER_SITE'] = urlsplit(target_url).hostname or ''
    return path, env

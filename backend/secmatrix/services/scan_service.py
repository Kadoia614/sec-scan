import hashlib
import json
import re
from urllib.parse import urlsplit

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


PROFILE_TOOLS = {
    'quick': ('httpx', 'testssl'),
    'web': ('httpx', 'testssl', 'nikto', 'dirb', 'nuclei', 'zap'),
    'api': ('nuclei', 'zap'),
    'repository': ('semgrep', 'gitleaks', 'trivy-repository'),
    'container': ('trivy-image',),
    'full': ('httpx', 'testssl', 'nikto', 'dirb', 'nuclei', 'nmap', 'zap',
             'semgrep', 'gitleaks', 'trivy-repository', 'trivy-image'),
}


def validate_scan_inputs(inputs, *, authorized, active_scan=False, active_authorized=False, confirmation=''):
    if not authorized:
        raise ValueError('Explicit authorization is required.')
    if not isinstance(inputs, dict):
        raise ValueError('Inputs must be a JSON object.')
    clean = {key: value for key, value in (inputs or {}).items() if value not in (None, '', [])}
    if not any(clean.get(key) for key in ('url', 'repository', 'source_archive', 'image', 'image_archive', 'api_spec')):
        raise ValueError('Provide at least one URL, repository, source archive, image, or API definition.')
    url = clean.get('url')
    if url:
        parsed = urlsplit(str(url).strip())
        if parsed.scheme not in ('http', 'https') or not parsed.hostname:
            raise ValueError('URL must use http:// or https:// and include a hostname.')
        if parsed.username or parsed.password or parsed.fragment:
            raise ValueError('URL credentials and fragments are not accepted.')
        clean['url'] = parsed.geturl()
        if active_scan:
            if not active_authorized:
                raise ValueError('Active scanning requires a second authorization acknowledgement.')
            if confirmation.strip().lower().rstrip('.') != parsed.hostname.lower().rstrip('.'):
                raise ValueError('Active scan confirmation must exactly match the target hostname.')
    elif active_scan:
        raise ValueError('Active scanning requires a URL target.')
    if clean.get('api_spec') and not url:
        raise ValueError('An API definition requires the base URL of the API.')
    repository = clean.get('repository')
    if repository:
        repository = str(repository).strip()
        parsed_repository = urlsplit(repository)
        scp_style = re.fullmatch(r'[A-Za-z0-9._-]+@[A-Za-z0-9.-]+:[^\s]+', repository)
        if not scp_style and (parsed_repository.scheme not in ('http', 'https', 'ssh') or not parsed_repository.hostname):
            raise ValueError('Repository must be an HTTP(S), SSH, or git@host:path URL.')
        if parsed_repository.username and parsed_repository.scheme in ('http', 'https'):
            raise ValueError('Repository credentials must be supplied through the credentials field.')
        clean['repository'] = repository
    return clean


def select_tools(profile, inputs, explicit_tools=None):
    if explicit_tools:
        allowed = {tool for tools in PROFILE_TOOLS.values() for tool in tools}
        selected = tuple(dict.fromkeys(str(tool).strip().lower() for tool in explicit_tools if str(tool).strip()))
        unknown = sorted(set(selected) - allowed)
        if unknown:
            raise ValueError('Unknown tools: ' + ', '.join(unknown))
        return selected
    if profile != 'smart' and profile != 'full':
        return PROFILE_TOOLS[profile]
    if profile == 'full':
        applicable = []
        if inputs.get('url'):
            applicable.extend(('httpx', 'testssl', 'nikto', 'dirb', 'nuclei', 'nmap', 'zap'))
        if inputs.get('repository') or inputs.get('source_archive'):
            applicable.extend(('semgrep', 'gitleaks', 'trivy-repository'))
        if inputs.get('image') or inputs.get('image_archive'):
            applicable.append('trivy-image')
        return tuple(applicable)
    tools = []
    if inputs.get('url'):
        tools.extend(PROFILE_TOOLS['web'])
    if inputs.get('api_spec'):
        tools.extend(PROFILE_TOOLS['api'])
    if inputs.get('repository') or inputs.get('source_archive'):
        tools.extend(PROFILE_TOOLS['repository'])
    if inputs.get('image') or inputs.get('image_archive'):
        tools.extend(PROFILE_TOOLS['container'])
    return tuple(dict.fromkeys(tools))


def _fernet():
    configured = getattr(settings, 'SCAN_CREDENTIAL_KEY', '')
    if not configured:
        raise ImproperlyConfigured('SCAN_CREDENTIAL_KEY is required when scan credentials are supplied.')
    try:
        key = configured.encode('ascii')
        Fernet(key)
    except (ValueError, UnicodeError) as exc:
        raise ImproperlyConfigured('SCAN_CREDENTIAL_KEY must be a Fernet key.') from exc
    return Fernet(key)


def encrypt_credentials(credentials):
    if not credentials:
        return ''
    payload = json.dumps(credentials, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return _fernet().encrypt(payload).decode('ascii')


def decrypt_credentials(token):
    if not token:
        return {}
    try:
        return json.loads(_fernet().decrypt(token.encode('ascii')).decode('utf-8'))
    except (InvalidToken, ValueError, json.JSONDecodeError) as exc:
        raise ValueError('Unable to decrypt scan credentials.') from exc


def fingerprint_finding(tool, rule_id, location, artifact=''):
    canonical = json.dumps(
        {'tool': tool, 'rule': rule_id, 'location': location or {}, 'artifact': artifact},
        sort_keys=True, separators=(',', ':'), ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()

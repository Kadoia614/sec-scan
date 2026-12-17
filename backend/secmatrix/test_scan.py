from cryptography.fernet import Fernet
from django.test import SimpleTestCase, override_settings

from secmatrix.services.scan_service import (
    decrypt_credentials, encrypt_credentials, fingerprint_finding,
    select_tools, validate_scan_inputs,
)


class ScanServiceTests(SimpleTestCase):
    def test_requires_explicit_authorization(self):
        with self.assertRaisesRegex(ValueError, 'authorization'):
            validate_scan_inputs({'url': 'https://example.com'}, authorized=False)

    def test_active_scan_requires_hostname_confirmation(self):
        with self.assertRaisesRegex(ValueError, 'confirmation'):
            validate_scan_inputs({'url': 'https://example.com'}, authorized=True,
                                 active_scan=True, active_authorized=True, confirmation='wrong.example')
        clean = validate_scan_inputs({'url': 'https://example.com'}, authorized=True,
                                     active_scan=True, active_authorized=True, confirmation='example.com')
        self.assertEqual(clean['url'], 'https://example.com')

    def test_smart_profile_selects_tools_by_input(self):
        tools = select_tools('smart', {'url': 'https://example.com', 'repository': 'repo'})
        self.assertIn('zap', tools)
        self.assertIn('semgrep', tools)
        self.assertIn('gitleaks', tools)
        self.assertIn('trivy-repository', tools)

    def test_full_profile_includes_nmap_and_only_applicable_input_tools(self):
        tools = select_tools('full', {'url': 'https://example.com'})
        self.assertIn('nmap', tools)
        self.assertNotIn('semgrep', tools)
        self.assertNotIn('trivy-image', tools)

    def test_api_definition_requires_base_url(self):
        with self.assertRaisesRegex(ValueError, 'base URL'):
            validate_scan_inputs({'api_spec': True}, authorized=True)

    def test_repository_rejects_local_paths_and_inline_http_credentials(self):
        with self.assertRaisesRegex(ValueError, 'Repository'):
            validate_scan_inputs({'repository': '/etc'}, authorized=True)
        with self.assertRaisesRegex(ValueError, 'credentials field'):
            validate_scan_inputs({'repository': 'https://user:secret@example.com/repo.git'}, authorized=True)

    @override_settings(SCAN_CREDENTIAL_KEY=Fernet.generate_key().decode('ascii'))
    def test_credentials_are_encrypted_at_rest(self):
        credentials = {'zap': {'password': 'never-plaintext'}}
        token = encrypt_credentials(credentials)
        self.assertNotIn('never-plaintext', token)
        self.assertEqual(decrypt_credentials(token), credentials)

    def test_fingerprint_is_stable(self):
        first = fingerprint_finding('semgrep', 'rule', {'path': 'a.py', 'line': 1})
        second = fingerprint_finding('semgrep', 'rule', {'line': 1, 'path': 'a.py'})
        self.assertEqual(first, second)

import json
import tempfile
import unittest
from pathlib import Path

from secscan.normalize import normalize_gitleaks, normalize_semgrep, normalize_trivy, write_sarif


class NormalizerTests(unittest.TestCase):
    def test_gitleaks_never_copies_secret(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'gitleaks.json'
            path.write_text(json.dumps([{
                'RuleID': 'generic-api-key', 'Description': 'API key', 'File': '.env',
                'StartLine': 2, 'Commit': 'abc', 'Fingerprint': 'safe-fingerprint',
                'Secret': 'must-not-appear',
            }]), encoding='utf-8')
            findings = normalize_gitleaks(path)
        self.assertEqual(findings[0]['severity'], 'high')
        self.assertNotIn('must-not-appear', json.dumps(findings))

    def test_semgrep_maps_location_and_severity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'semgrep.json'
            path.write_text(json.dumps({'results': [{
                'check_id': 'python.django.security.audit.xss', 'path': 'views.py',
                'start': {'line': 7, 'col': 2},
                'extra': {'message': 'Unsafe output', 'severity': 'ERROR', 'metadata': {'cwe': 'CWE-79'}},
            }]}), encoding='utf-8')
            findings = normalize_semgrep(path)
        self.assertEqual(findings[0]['severity'], 'high')
        self.assertEqual(findings[0]['location']['line'], 7)

    def test_trivy_redacts_secret_payload(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'trivy.json'
            path.write_text(json.dumps({'Results': [{'Target': '.env', 'Secrets': [{
                'RuleID': 'aws-access-key-id', 'Title': 'AWS key', 'StartLine': 1, 'Match': 'AKIASECRET'
            }]}]}), encoding='utf-8')
            findings = normalize_trivy(path, 'trivy-repository')
        self.assertNotIn('AKIASECRET', json.dumps(findings))
        self.assertTrue(findings[0]['evidence']['redacted'])

    def test_writes_sarif_21(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'findings.sarif'
            write_sarif([{
                'tool': 'semgrep', 'rule_id': 'rule', 'title': 'Finding', 'severity': 'medium',
                'description': 'Description', 'location': {'path': 'a.py', 'line': 3}, 'fingerprint': 'abc',
            }], output)
            payload = json.loads(output.read_text(encoding='utf-8'))
        self.assertEqual(payload['version'], '2.1.0')


if __name__ == '__main__':
    unittest.main()

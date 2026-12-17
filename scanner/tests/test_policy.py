import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from secscan.policy import PolicyError, validate_target


PUBLIC_DNS = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
PRIVATE_DNS = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))]


class TargetPolicyTests(unittest.TestCase):
    @patch("secscan.policy.socket.getaddrinfo", return_value=PUBLIC_DNS)
    def test_requires_authorization(self, _mock_dns):
        with self.assertRaisesRegex(PolicyError, "authorization"):
            validate_target("https://example.com", authorized=False)

    @patch("secscan.policy.socket.getaddrinfo", return_value=PUBLIC_DNS)
    def test_accepts_public_https_target(self, _mock_dns):
        target = validate_target("https://example.com", authorized=True)
        self.assertEqual(target.hostname, "example.com")
        self.assertEqual(target.url, "https://example.com/")

    @patch("secscan.policy.socket.getaddrinfo", return_value=PRIVATE_DNS)
    def test_private_target_requires_explicit_flag(self, _mock_dns):
        with self.assertRaisesRegex(PolicyError, "non-public"):
            validate_target("https://localhost", authorized=True)
        target = validate_target("https://localhost", authorized=True, allow_private=True)
        self.assertEqual(target.resolved_addresses, ("127.0.0.1",))

    @patch("secscan.policy.socket.getaddrinfo", return_value=PUBLIC_DNS)
    def test_scope_file_uses_exact_host_matches(self, _mock_dns):
        with tempfile.TemporaryDirectory() as directory:
            scope = Path(directory) / "scope.json"
            scope.write_text(json.dumps({"allowed_hosts": ["example.com"]}), encoding="utf-8")
            validate_target("https://example.com", authorized=True, scope_file=scope)
            with self.assertRaisesRegex(PolicyError, "allowed_hosts"):
                validate_target("https://api.example.com", authorized=True, scope_file=scope)

    def test_rejects_url_credentials(self):
        with self.assertRaisesRegex(PolicyError, "credentials"):
            validate_target("https://user:pass@example.com", authorized=True)


if __name__ == "__main__":
    unittest.main()

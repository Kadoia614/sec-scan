import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from secscan.policy import ValidatedTarget
from secscan.runner import run_scan


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.https_target = ValidatedTarget(
            "https://example.com/", "example.com", 443, ("93.184.216.34",)
        )
        self.http_target = ValidatedTarget(
            "http://example.com/", "example.com", 80, ("93.184.216.34",)
        )

    @patch("secscan.runner._find_executable", return_value=None)
    def test_dry_run_records_commands_even_when_tools_are_not_installed(self, _mock_find):
        with tempfile.TemporaryDirectory() as directory:
            output, manifest = run_scan(
                self.https_target,
                ("nikto",),
                Path(directory),
                profile="custom",
                dry_run=True,
                strict_tools=False,
                wordlist="/wordlists/common.txt",
            )
            self.assertTrue((output / "manifest.json").exists())
        result = manifest["results"][0]
        self.assertEqual(result["status"], "planned")
        self.assertEqual(result["command"][0], "nikto")
        self.assertFalse(result["executable_available"])

    @patch("secscan.runner._find_executable", return_value="testssl.sh")
    def test_tls_scanner_is_not_run_for_plain_http(self, _mock_find):
        with tempfile.TemporaryDirectory() as directory:
            _, manifest = run_scan(
                self.http_target,
                ("testssl",),
                Path(directory),
                profile="quick",
                dry_run=True,
                strict_tools=False,
                wordlist="unused",
            )
        self.assertEqual(manifest["results"][0]["status"], "not_applicable")


if __name__ == "__main__":
    unittest.main()

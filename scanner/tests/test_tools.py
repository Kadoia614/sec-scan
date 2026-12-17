import tempfile
import unittest
from pathlib import Path

from secscan.policy import ValidatedTarget
from secscan.tools import PROFILES, TOOL_SPECS, build_command


class ToolCommandTests(unittest.TestCase):
    def setUp(self):
        self.target = ValidatedTarget("https://example.com/", "example.com", 443, ("93.184.216.34",))

    def test_all_profile_tools_have_builders(self):
        with tempfile.TemporaryDirectory() as directory:
            for tool, spec in TOOL_SPECS.items():
                if spec.input_kind != "url":
                    continue
                command, output = build_command(
                    tool, tool, self.target, Path(directory), wordlist="/wordlists/common.txt"
                )
                self.assertEqual(command[0], tool)
                self.assertTrue(str(output).startswith(directory))

    def test_default_profile_is_low_impact(self):
        self.assertEqual(PROFILES["quick"], ("httpx", "testssl"))
        self.assertNotIn("dirb", PROFILES["quick"])
        self.assertNotIn("nuclei", PROFILES["quick"])

    def test_repository_profile_has_all_source_scanners(self):
        self.assertEqual(PROFILES["repository"], ("semgrep", "gitleaks", "trivy-repository"))

    def test_gitleaks_always_redacts_secret_values(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory) / "repo"
            repo.mkdir()
            command, _ = build_command(
                "gitleaks", "gitleaks", None, Path(directory), wordlist="unused", repository=repo
            )
        self.assertIn("--redact=100", command)

    def test_nuclei_excludes_intrusive_templates_and_oob(self):
        with tempfile.TemporaryDirectory() as directory:
            command, _ = build_command(
                "nuclei", "nuclei", self.target, Path(directory), wordlist="unused"
            )
        joined = " ".join(command)
        self.assertIn("dos,fuzz,intrusive,bruteforce", joined)
        self.assertIn("-no-interactsh", command)
        self.assertIn("/opt/nuclei-templates", command)

    def test_nmap_uses_tcp_connect_and_rate_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            command, _ = build_command("nmap", "nmap", self.target, Path(directory), wordlist="unused")
        self.assertIn("-sT", command)
        self.assertIn("--max-rate", command)
        self.assertNotIn("-sS", command)


if __name__ == "__main__":
    unittest.main()

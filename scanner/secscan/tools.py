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


TOOL_SPECS = {
    "httpx": ToolSpec("httpx", ("httpx",), 300, "HTTP fingerprint and technology detection"),
    "testssl": ToolSpec("testssl", ("testssl.sh", "testssl"), 900, "TLS configuration review"),
    "nikto": ToolSpec("nikto", ("nikto",), 900, "Conservative web misconfiguration checks"),
    "dirb": ToolSpec("dirb", ("dirb",), 900, "Rate-limited content discovery without recursion"),
    "nuclei": ToolSpec("nuclei", ("nuclei",), 900, "Template checks excluding intrusive and DoS tags"),
    "nmap": ToolSpec("nmap", ("nmap",), 600, "TCP connect scan of the 100 most common ports"),
}


PROFILES = {
    "quick": ("httpx", "testssl"),
    "web": ("httpx", "testssl", "nikto", "dirb", "nuclei"),
    "full": ("httpx", "testssl", "nikto", "dirb", "nuclei", "nmap"),
}


def build_command(
    tool: str,
    executable: str,
    target: ValidatedTarget,
    output_dir: Path,
    *,
    wordlist: str,
) -> tuple[list[str], Path]:
    if tool == "httpx":
        output = output_dir / "httpx.jsonl"
        return [
            executable, "-u", target.url, "-json", "-o", str(output),
            "-status-code", "-title", "-tech-detect", "-web-server",
            "-rate-limit", "5", "-threads", "2", "-timeout", "8", "-retries", "1", "-silent",
        ], output
    if tool == "testssl":
        output = output_dir / "testssl.json"
        return [
            executable, "--quiet", "--warnings", "batch", "--ids-friendly",
            "--connect-timeout", "5", "--openssl-timeout", "5", "--jsonfile", str(output), target.url,
        ], output
    if tool == "nikto":
        output = output_dir / "nikto.json"
        return [
            executable, "-h", target.url, "-Format", "json", "-output", str(output),
            "-Tuning", "123b", "-Pause", "1", "-maxtime", "10m", "-nointeractive",
        ], output
    if tool == "dirb":
        output = output_dir / "dirb.txt"
        return [
            executable, target.url, wordlist, "-o", str(output), "-S", "-r", "-z", "200",
        ], output
    if tool == "nuclei":
        output = output_dir / "nuclei.jsonl"
        return [
            executable, "-u", target.url, "-jsonl", "-o", str(output),
            "-severity", "info,low,medium,high,critical", "-rate-limit", "5",
            "-concurrency", "2", "-bulk-size", "2", "-timeout", "8", "-retries", "1",
            "-exclude-tags", "dos,fuzz,intrusive,bruteforce", "-no-interactsh", "-disable-update-check",
            "-templates", "/opt/nuclei-templates",
        ], output
    if tool == "nmap":
        output = output_dir / "nmap.xml"
        return [
            executable, "-sT", "-sV", "--version-light", "-T3", "--top-ports", "100",
            "--max-rate", "50", "--host-timeout", "5m", "-oX", str(output), target.hostname,
        ], output
    raise KeyError(f"unknown tool: {tool}")

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .policy import PolicyError, validate_target
from .runner import run_scan
from .tools import PROFILES, TOOL_SPECS, smart_tools


DEFAULT_WORDLIST = "/usr/share/dirb/wordlists/common.txt"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sec-scan",
        description="Run conservative security checks against an explicitly authorized target.",
    )
    parser.add_argument("target", nargs="?", help="Authorized HTTP(S) target")
    parser.add_argument("--repo", type=Path, help="Local source repository or extracted archive")
    parser.add_argument("--image", help="Container image reference")
    parser.add_argument("--image-archive", type=Path, help="Docker/OCI image archive")
    parser.add_argument("--api-spec", type=Path, help="OpenAPI definition used by ZAP")
    parser.add_argument("--profile", choices=['smart', *sorted(PROFILES)], default="smart")
    parser.add_argument("--tools", help="Comma-separated tool override")
    parser.add_argument("--output", type=Path, default=Path("scan-results"))
    parser.add_argument("--scope-file", type=Path, help="JSON file with an allowed_hosts array")
    parser.add_argument("--allow-private", action="store_true", help="Permit authorized RFC1918/loopback targets")
    parser.add_argument("--authorized", action="store_true", help="Acknowledge explicit permission to scan the target")
    parser.add_argument("--active-scan", action="store_true", help="Enable the explicitly authorized ZAP active scan")
    parser.add_argument("--active-authorized", action="store_true", help="Second acknowledgement required for active scanning")
    parser.add_argument("--dry-run", action="store_true", help="Write the plan without executing tools")
    parser.add_argument("--strict-tools", action="store_true", help="Fail when a selected executable is unavailable")
    parser.add_argument("--wordlist", default=os.environ.get("SECSCAN_WORDLIST", DEFAULT_WORDLIST))
    parser.add_argument("--list-tools", action="store_true")
    return parser


def _selected_tools(args: argparse.Namespace, target) -> tuple[str, ...]:
    if not args.tools:
        if args.profile == 'smart':
            return smart_tools(target=target, repository=args.repo, image=args.image or args.image_archive,
                               api_spec=args.api_spec)
        return PROFILES[args.profile]
    selected = tuple(dict.fromkeys(item.strip().lower() for item in args.tools.split(",") if item.strip()))
    unknown = sorted(set(selected) - set(TOOL_SPECS))
    if unknown:
        raise PolicyError("unknown tools: " + ", ".join(unknown))
    if not selected:
        raise PolicyError("--tools did not select a tool")
    return selected


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.list_tools:
        for name, spec in TOOL_SPECS.items():
            profiles = ", ".join(profile for profile, tools in PROFILES.items() if name in tools)
            print(f"{name:8} {spec.description} [{profiles}]")
        return 0
    if not any((args.target, args.repo, args.image, args.image_archive, args.api_spec)):
        parser.error("provide a URL target, --repo, --image, --image-archive, or --api-spec")

    try:
        if not args.authorized:
            raise PolicyError("explicit authorization is required (--authorized)")
        target = validate_target(args.target, authorized=True, allow_private=args.allow_private,
                                 scope_file=args.scope_file) if args.target else None
        if args.active_scan and (not args.active_authorized or not target):
            raise PolicyError("active scanning requires a URL, --active-scan and --active-authorized")
        if args.repo and not args.repo.is_dir():
            raise PolicyError("--repo must point to an existing directory")
        if args.image_archive and not args.image_archive.is_file():
            raise PolicyError("--image-archive must point to an existing file")
        if args.api_spec and not args.api_spec.is_file():
            raise PolicyError("--api-spec must point to an existing file")
        if args.api_spec and not target:
            raise PolicyError("--api-spec requires the API base URL target")
        selected = _selected_tools(args, target)
        if not selected:
            raise PolicyError("the selected profile has no applicable tools")
        output_dir, manifest = run_scan(
            target,
            selected,
            args.output,
            profile=args.profile if not args.tools else "custom",
            dry_run=args.dry_run,
            strict_tools=args.strict_tools,
            wordlist=args.wordlist,
            repository=args.repo,
            image=args.image,
            image_archive=args.image_archive,
            api_spec=args.api_spec,
            active_scan=args.active_scan,
        )
    except (PolicyError, RuntimeError, OSError) as exc:
        print(f"sec-scan: {exc}", file=sys.stderr)
        return 2

    print(json.dumps({"output_dir": str(output_dir), "results": manifest["results"]}, ensure_ascii=False))
    return 1 if any(item["status"] in {"failed", "timeout"} for item in manifest["results"]) else 0

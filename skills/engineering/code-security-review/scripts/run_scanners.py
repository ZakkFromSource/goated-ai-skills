"""Run the project's own secret scanner and dependency auditor, read-only.

For code-security-review's script step. The script looks for each scanner it
knows how to read, runs the ones the project already has, and reports their
findings in one format. It names each scanner that is missing and installs
nothing. Judging the findings stays with the skill: a finding here is a lead
to verify, not a verdict.

Known scanners are examples, never requirements:

- secrets: gitleaks (`gitleaks dir`) and detect-secrets (`detect-secrets scan`);
- dependencies: osv-scanner, and `npm audit` where a package-lock.json exists.

It writes nothing: each scanner prints its report to standard output. A
secret's value is never printed, only its file, line and rule. `npm audit`
and osv-scanner query an advisory database over the network.

`--recorded DIR` reads output saved earlier, one file per scanner named
`<scanner>.json` (such as a CI job's report), instead of running anything;
a scanner with no saved file counts as missing. The golden cases use it.

Exit codes: 0 when every scanner that ran found nothing, 1 for a finding or
a scanner that failed, 2 for misuse.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath
from typing import Callable

TIMEOUT_SECONDS = 600
SECRETS, DEPENDENCIES = "secrets", "dependencies"
MISSING = "not found; nothing was installed"


class Misuse(Exception):
    """The script was pointed at a folder it cannot read."""


class BadOutput(Exception):
    """A scanner's output is not the report its reader expects."""


@dataclass
class Finding:
    """One scanner finding in the common format. `location` is a path
    relative to the scanned folder, with `:line` for a secret; `ids` are the
    rule or advisory ids; `package`, `version` and `severity` are None where
    the scanner gives none."""

    category: str
    tool: str
    location: str
    ids: list[str]
    package: str | None = None
    version: str | None = None
    severity: str | None = None


@dataclass
class ToolResult:
    """What happened to one scanner: `status` is ran, missing, not
    applicable or failed, and `detail` says why when that needs saying."""

    category: str
    tool: str
    status: str
    detail: str | None = None
    findings: int = 0


@dataclass
class Report:
    root: str
    tools: list[ToolResult] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)


@dataclass
class Scanner:
    """How to find, run and read one scanner. `needs` is a file the project
    must have for the scanner to apply; `ok_exits` are the exit codes that
    still carry a report; `quiet_exits` map an exit code that carries no
    report but is no failure to what it means."""

    name: str
    category: str
    command: str
    args: list[str]
    read: Callable[[str, Path], list[Finding]]
    needs: str | None = None
    ok_exits: tuple[int, ...] = (0, 1)
    quiet_exits: dict[int, str] = field(default_factory=dict)


def relative_location(path: str, root: Path) -> str:
    """A scanner's path relative to the scanned folder when it lies inside
    it, else as the scanner printed it, with forward slashes."""

    candidate = Path(path)
    if candidate.is_absolute():
        try:
            return candidate.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            pass
    return PurePosixPath(path.replace("\\", "/")).as_posix()


def read_gitleaks(output: str, root: Path) -> list[Finding]:
    data = json.loads(output) if output.strip() else []
    if not isinstance(data, list):
        raise BadOutput("expected a JSON list of findings")
    # Only where and which rule: never Secret or Match, which hold the value.
    return [
        Finding(SECRETS, "gitleaks", f"{relative_location(str(item['File']), root)}:{item['StartLine']}",
                [str(item["RuleID"])])
        for item in data
    ]


def read_detect_secrets(output: str, root: Path) -> list[Finding]:
    data = json.loads(output)
    results = data.get("results") if isinstance(data, dict) else None
    if not isinstance(results, dict):
        raise BadOutput("expected a JSON object with results")
    # Never hashed_secret: the hash of a short secret can be reversed.
    return [
        Finding(SECRETS, "detect-secrets", f"{relative_location(path, root)}:{item['line_number']}",
                [str(item["type"])])
        for path, items in results.items()
        for item in items
    ]


def read_osv_scanner(output: str, root: Path) -> list[Finding]:
    data = json.loads(output)
    results = data.get("results") if isinstance(data, dict) else None
    if not isinstance(results, list):
        raise BadOutput("expected a JSON object with results")
    findings = []
    for source in results:
        location = relative_location(str(source["source"]["path"]), root)
        for package in source.get("packages") or []:
            info = package["package"]
            # A group is one advisory under all its aliases; older reports
            # without groups give one per vulnerability.
            groups = package.get("groups") or [
                {"ids": [vulnerability["id"]]} for vulnerability in package.get("vulnerabilities") or []
            ]
            for group in groups:
                findings.append(Finding(
                    DEPENDENCIES, "osv-scanner", location, sorted(str(i) for i in group["ids"]),
                    str(info["name"]), str(info.get("version") or "") or None,
                    group.get("max_severity") or None,
                ))
    return findings


def read_npm_audit(output: str, root: Path) -> list[Finding]:
    data = json.loads(output)
    vulnerabilities = data.get("vulnerabilities") if isinstance(data, dict) else None
    if not isinstance(vulnerabilities, dict):
        raise BadOutput("expected a JSON object with vulnerabilities, from npm 7 or later")
    findings = []
    for name, item in vulnerabilities.items():
        # `via` holds advisories, or the names of the packages a risk comes through.
        advisories = [via for via in item.get("via") or [] if isinstance(via, dict)]
        ids = sorted(str(via.get("url") or via.get("source")).rstrip("/").rsplit("/", 1)[-1]
                     for via in advisories)
        if not ids:
            ids = ["via " + ", ".join(sorted(str(via) for via in item.get("via") or []))]
        findings.append(Finding(
            DEPENDENCIES, "npm-audit", "package-lock.json", ids, str(name),
            str(item["range"]) if item.get("range") else None, item.get("severity") or None,
        ))
    return findings


SCANNERS = [
    Scanner("gitleaks", SECRETS, "gitleaks",
            ["dir", ".", "--report-format", "json", "--report-path", "-",
             "--redact", "--no-banner", "--exit-code", "1"],
            read_gitleaks),
    Scanner("detect-secrets", SECRETS, "detect-secrets", ["scan"], read_detect_secrets,
            ok_exits=(0,)),
    Scanner("osv-scanner", DEPENDENCIES, "osv-scanner", ["--format", "json", "-r", "."],
            read_osv_scanner, quiet_exits={128: "found no package source"}),
    Scanner("npm-audit", DEPENDENCIES, "npm", ["audit", "--json"], read_npm_audit,
            needs="package-lock.json"),
]


def find_executable(command: str, root: Path) -> str | None:
    """The scanner's program from an absolute PATH folder outside the scanned
    folder, or None. The project under review is untrusted: on Windows a bare
    name is also looked up in the current folder, and a relative PATH entry
    resolves against it, so either would let a reviewed project plant a
    scanner-named program that this script then runs."""

    untrusted = root.resolve()
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        folder = Path(entry)
        if not entry or not folder.is_absolute() or folder.resolve().is_relative_to(untrusted):
            continue
        found = shutil.which(command, path=entry)
        # Windows puts the current folder before `path`; keep only a match in `entry`.
        if found is not None and Path(found).resolve().parent == folder.resolve():
            return found
    return None


def run_scanner(scanner: Scanner, root: Path, recorded: Path | None) -> tuple[ToolResult, list[Finding]]:
    """Run or replay one scanner. Every outside failure, a missing tool, a
    bad exit or output it cannot read, becomes the result's status here."""

    result = ToolResult(scanner.category, scanner.name, "ran")
    if scanner.needs and not (root / scanner.needs).is_file():
        result.status, result.detail = "not applicable", f"no {scanner.needs}"
        return result, []

    if recorded is not None:
        saved = recorded / f"{scanner.name}.json"
        if not saved.is_file():
            result.status, result.detail = "missing", MISSING
            return result, []
        output = saved.read_text(encoding="utf-8")
    else:
        executable = find_executable(scanner.command, root)
        if executable is None:
            result.status, result.detail = "missing", MISSING
            return result, []
        try:
            run = subprocess.run(
                [executable, *scanner.args], cwd=root, capture_output=True,
                stdin=subprocess.DEVNULL, timeout=TIMEOUT_SECONDS, check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            result.status, result.detail = "failed", type(exc).__name__
            return result, []
        if run.returncode in scanner.quiet_exits:
            result.detail = scanner.quiet_exits[run.returncode]
            return result, []
        if run.returncode not in scanner.ok_exits:
            result.status, result.detail = "failed", f"exit {run.returncode}"
            return result, []
        output = run.stdout.decode("utf-8", "replace")

    try:
        findings = scanner.read(output, root)
    except BadOutput as exc:
        result.status, result.detail = "failed", str(exc)
        return result, []
    except (ValueError, KeyError, TypeError, AttributeError):
        result.status, result.detail = "failed", "its output is not the report this script reads"
        return result, []
    result.findings = len(findings)
    return result, findings


def scan(root: Path, label: str, recorded: Path | None) -> Report:
    report = Report(label)
    for scanner in SCANNERS:
        result, findings = run_scanner(scanner, root, recorded)
        report.tools.append(result)
        report.findings.extend(findings)
    report.findings.sort(key=lambda f: (f.category, f.tool, f.location, f.package or "", f.ids))
    for category, what in ((SECRETS, "secret scanner"), (DEPENDENCIES, "dependency auditor")):
        if not any(tool.category == category and tool.status == "ran" for tool in report.tools):
            report.gaps.append(f"no {what} ran: review {category} by reading the change")
    return report


def render_text(report: Report) -> str:
    lines = [
        f"Security scans of {report.root}, read-only: nothing was installed or written. "
        "Findings are leads to verify, not verdicts.",
        "", "Tools:",
    ]
    for tool in report.tools:
        if tool.status == "ran":
            state = f"ran, {tool.findings} finding{'' if tool.findings == 1 else 's'}"
            if tool.detail:
                state += f" ({tool.detail})"
        else:
            state = f"{tool.status} ({tool.detail})"
        lines.append(f"- {tool.category}/{tool.tool}: {state}")
    if report.findings:
        lines += ["", "Findings:"]
        for finding in report.findings:
            where = [finding.location]
            if finding.package:
                where.append(" ".join(part for part in (finding.package, finding.version) if part))
            line = f"- {finding.category}/{finding.tool}: {': '.join(where)}: {', '.join(finding.ids)}"
            if finding.severity:
                line += f" (severity {finding.severity})"
            lines.append(line)
    if report.gaps:
        lines += ["", "Gaps:"] + [f"- {gap}" for gap in report.gaps]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(
        description="Run the project's own secret scanner and dependency auditor and report "
        "their findings in one format. Installs nothing and writes nothing.",
        epilog="Exit codes: 0 nothing found, 1 a finding or a failed scanner, 2 misuse.",
    )
    parser.add_argument("root", nargs="?", default=".", help="the project folder to scan (default: .)")
    parser.add_argument("--recorded", metavar="DIR",
                        help="read saved scanner output, DIR/<scanner>.json, instead of running scanners")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)

    root = Path(args.root)
    recorded = Path(args.recorded) if args.recorded else None
    try:
        for folder in (root, recorded):
            if folder is not None and not folder.is_dir():
                raise Misuse(f"not a folder: {folder.as_posix()}")
    except Misuse as exc:
        print(f"run_scanners.py: {exc}", file=sys.stderr)
        return 2

    report = scan(root, root.as_posix(), recorded)
    if args.json:
        sys.stdout.write(json.dumps(asdict(report), indent=2) + "\n")
    else:
        sys.stdout.write(render_text(report))
    failed = any(tool.status == "failed" for tool in report.tools)
    return 1 if report.findings or failed else 0


if __name__ == "__main__":
    sys.exit(main())

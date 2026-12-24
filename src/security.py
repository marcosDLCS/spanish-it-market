"""Repository hygiene, secret scanner, and tracked-data guard for Spanish IT Market (sim)."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tomllib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

DISALLOWED_RUNTIME_DEPS: Final[frozenset[str]] = frozenset(
    {
        "bokeh",
        "django",
        "flask",
        "matplotlib",
        "pandas",
        "playwright",
        "plotly",
        "requests",
        "selenium",
    }
)
_DEP_PIN_RE: Final[re.Pattern[str]] = re.compile(
    r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]+\])?\s*(>=|==|~=)\s*[0-9]"
)
_DEP_NAME_RE: Final[re.Pattern[str]] = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")

TRACKED_FORBIDDEN_PREFIXES: Final[tuple[str, ...]] = (
    ".input/",
    ".curated/",
    ".output/",
    ".venv/",
)

IGNORED_DIRS: Final[frozenset[str]] = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        ".pytest_cache",
        ".ruff_cache",
        "__pycache__",
        ".input",
        ".output",
        ".curated",
        "build",
        "dist",
    }
)

IGNORED_EXTENSIONS: Final[frozenset[str]] = frozenset(
    {
        ".dylib",
        ".gif",
        ".gz",
        ".ico",
        ".jpeg",
        ".jpg",
        ".pdf",
        ".png",
        ".pyc",
        ".pyo",
        ".so",
        ".tar",
        ".webp",
        ".whl",
        ".xlsx",
        ".xls",
        ".zip",
    }
)

LOCAL_PATH_PATTERNS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("file URI", re.compile(r"fi" + r"le:///[^\s'\"`)]+", re.IGNORECASE)),
    (
        "POSIX home path",
        re.compile(r"/(?:Us" + r"ers|ho" + r"me)/[a-zA-Z0-9._-]+/\S*"),
    ),
    (
        "Windows user path",
        re.compile(r"[A-Za-z]:\\Us" + r"ers\\[a-zA-Z0-9._-]+\\\S*"),
    ),
)

SECRET_PATTERN_RULES: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    (
        "private key block",
        re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
    ),
    ("bearer token", re.compile(r"(?i)\bbearer\s+[a-z0-9_\-\.]{20,}\b")),
    (
        "credential assignment",
        re.compile(
            r"(?i)\b(?:api[_-]?key|secret[_-]?token|auth[_-]?token|access[_-]?token)"
            r"\s*[:=]\s*['\"][a-zA-Z0-9_\-/.+=]{8,}['\"]"
        ),
    ),
    ("AWS access key", re.compile(r"\bAK" + r"IA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh" + r"[pousr]_[A-Za-z0-9_]{36,}\b")),
    ("Slack token", re.compile(r"\bxo" + r"x[baprs]-[0-9a-zA-Z]{10,48}\b")),
)


@dataclass(frozen=True)
class SecurityFinding:
    """Single hygiene or security finding with redacted excerpt."""

    location: str
    rule: str
    excerpt: str
    line_number: int | None = None

    def format_line(self) -> str:
        """Render a concise single-line diagnostic suitable for CLI/CI output."""
        loc = (
            f"{self.location}:{self.line_number}" if self.line_number is not None else self.location
        )
        return f"[{self.rule}] {loc} -> {self.excerpt}"


def mask_sensitive(value: str) -> str:
    """Mask sensitive matched values so raw secrets are never printed to logs."""
    cleaned = value.strip()
    if len(cleaned) <= 8:
        return "***"
    return f"{cleaned[:4]}***{cleaned[-2:]}"


def check_forbidden_tracked_path(rel_path: str) -> SecurityFinding | None:
    """Flag any git-tracked or staged path inside untracked runtime directories."""
    normalized = rel_path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    for prefix in TRACKED_FORBIDDEN_PREFIXES:
        if normalized == prefix.rstrip("/") or normalized.startswith(prefix):
            return SecurityFinding(
                location=rel_path,
                rule="tracked runtime directory",
                excerpt=prefix,
            )
    return None


def scan_text(text: str, location: str) -> list[SecurityFinding]:
    """Scan UTF-8 text line by line for local filesystem paths and secret patterns."""
    findings: list[SecurityFinding] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for rule_name, pattern in SECRET_PATTERN_RULES:
            match = pattern.search(line)
            if match:
                findings.append(
                    SecurityFinding(
                        location=location,
                        rule=rule_name,
                        excerpt=mask_sensitive(match.group(0)),
                        line_number=line_no,
                    )
                )
        for rule_name, pattern in LOCAL_PATH_PATTERNS:
            match = pattern.search(line)
            if match:
                findings.append(
                    SecurityFinding(
                        location=location,
                        rule=rule_name,
                        excerpt=mask_sensitive(match.group(0)),
                        line_number=line_no,
                    )
                )
    return findings


def _should_skip_path(path: Path) -> bool:
    for part in path.parts:
        if part in IGNORED_DIRS or part.endswith(".egg-info"):
            return True
    return path.suffix.lower() in IGNORED_EXTENSIONS


def scan_file(path: Path, base_dir: Path | None = None) -> list[SecurityFinding]:
    """Scan a single file on disk if it is a non-ignored text file."""
    if _should_skip_path(path) or not path.is_file():
        return []
    label = str(path.relative_to(base_dir)) if base_dir else str(path)
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError, OSError:
        return []
    return scan_text(content, label)


def scan_directory(root: Path) -> list[SecurityFinding]:
    """Recursively scan workspace text files for paths and secrets."""
    findings: list[SecurityFinding] = []
    for candidate in sorted(root.rglob("*")):
        if candidate.is_file():
            findings.extend(scan_file(candidate, base_dir=root))
    return findings


def parse_unified_diff_additions(diff_text: str) -> list[tuple[str, str]]:
    """Extract (file_path, added_line) tuples from a unified git diff output."""
    additions: list[tuple[str, str]] = []
    current_file = "<diff>"
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:].strip()
        elif line.startswith("+") and not line.startswith("+++"):
            additions.append((current_file, line[1:]))
    return additions


def _run_git(args: Sequence[str], cwd: Path) -> str | None:
    try:
        res = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    if res.returncode != 0:
        return None
    return res.stdout


def scan_tracked_paths(repo_root: Path) -> list[SecurityFinding]:
    """Scan git-tracked paths to ensure no runtime/raw data folders are tracked."""
    out = _run_git(["ls-files"], repo_root)
    if out is None:
        return []
    findings: list[SecurityFinding] = []
    for rel_path in out.splitlines():
        cleaned = rel_path.strip()
        if not cleaned:
            continue
        hit = check_forbidden_tracked_path(cleaned)
        if hit is not None:
            findings.append(hit)
    return findings


def scan_staged(repo_root: Path) -> list[SecurityFinding]:
    """Scan staged file paths and staged unified diff additions."""
    findings: list[SecurityFinding] = []
    staged_names = _run_git(["diff", "--cached", "--name-only", "--diff-filter=ACMR"], repo_root)
    if staged_names:
        for rel_path in staged_names.splitlines():
            hit = check_forbidden_tracked_path(rel_path.strip())
            if hit is not None:
                findings.append(hit)

    diff_text = _run_git(["diff", "--cached", "--unified=0", "--no-color"], repo_root)
    if diff_text:
        for file_path, added_line in parse_unified_diff_additions(diff_text):
            if _should_skip_path(Path(file_path)):
                continue
            findings.extend(scan_text(added_line, f"staged:{file_path}"))
    return findings


def scan_history(repo_root: Path) -> list[SecurityFinding]:
    """Scan git commit history in a single pass for leaked secrets, paths, or runtime folders."""
    findings: list[SecurityFinding] = []
    tracked_hist = _run_git(["log", "--all", "--name-only", "--pretty=format:"], repo_root)
    if tracked_hist:
        seen_paths: set[str] = set()
        for rel_path in tracked_hist.splitlines():
            cleaned = rel_path.strip()
            if not cleaned or cleaned in seen_paths:
                continue
            seen_paths.add(cleaned)
            hit = check_forbidden_tracked_path(cleaned)
            if hit is not None:
                findings.append(hit)

    diff_log = _run_git(
        ["log", "--all", "-p", "--unified=0", "--no-color", "--pretty=format:COMMIT:%H"],
        repo_root,
    )
    if diff_log:
        current_commit = "unknown"
        current_file = "<history>"
        for line in diff_log.splitlines():
            if line.startswith("COMMIT:"):
                current_commit = line[7:15]
            elif line.startswith("+++ b/"):
                current_file = line[6:].strip()
            elif line.startswith("+") and not line.startswith("+++"):
                if _should_skip_path(Path(current_file)):
                    continue
                findings.extend(scan_text(line[1:], f"git:{current_commit}:{current_file}"))
    return findings


def audit_pyproject_dependencies(pyproject_path: Path) -> list[SecurityFinding]:
    """Verify runtime dependencies in pyproject.toml have explicit pins and stay lean."""
    if not pyproject_path.is_file():
        return []
    try:
        parsed = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return [
            SecurityFinding(
                location=pyproject_path.name,
                rule="invalid pyproject.toml",
                excerpt=str(exc)[:80],
            )
        ]

    project = parsed.get("project")
    deps = project.get("dependencies") if isinstance(project, dict) else None
    if not isinstance(deps, list):
        return []

    findings: list[SecurityFinding] = []
    for raw_dep in deps:
        if not isinstance(raw_dep, str):
            continue
        name_match = _DEP_NAME_RE.match(raw_dep)
        pkg_name = name_match.group(1).lower().replace("_", "-") if name_match else raw_dep.strip()
        if pkg_name in DISALLOWED_RUNTIME_DEPS:
            findings.append(
                SecurityFinding(
                    location=pyproject_path.name,
                    rule="disallowed runtime dependency",
                    excerpt=pkg_name,
                )
            )
        if not _DEP_PIN_RE.match(raw_dep):
            findings.append(
                SecurityFinding(
                    location=pyproject_path.name,
                    rule="unpinned dependency",
                    excerpt=raw_dep.strip()[:60],
                )
            )
    return findings


def run_security_audit(
    repo_root: Path,
    *,
    staged: bool = False,
    files_only: bool = False,
    history_only: bool = False,
    scan_path: Path | None = None,
) -> list[SecurityFinding]:
    """Execute the requested security and hygiene checks."""
    if scan_path is not None:
        target = scan_path.resolve()
        return scan_directory(target) if target.is_dir() else scan_file(target)
    if staged:
        findings = scan_staged(repo_root)
        staged_names = (
            _run_git(["diff", "--cached", "--name-only", "--diff-filter=ACMR"], repo_root) or ""
        )
        if "pyproject.toml" in {line.strip() for line in staged_names.splitlines()}:
            findings.extend(audit_pyproject_dependencies(repo_root / "pyproject.toml"))
        return findings
    if history_only:
        return scan_history(repo_root)

    findings = scan_directory(repo_root)
    findings.extend(scan_tracked_paths(repo_root))
    findings.extend(audit_pyproject_dependencies(repo_root / "pyproject.toml"))
    if not files_only:
        findings.extend(scan_history(repo_root))
    return findings


def _dedupe(findings: Iterable[SecurityFinding]) -> list[SecurityFinding]:
    seen: set[tuple[str, str, str, int | None]] = set()
    unique: list[SecurityFinding] = []
    for item in findings:
        key = (item.location, item.rule, item.excerpt, item.line_number)
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def build_arg_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser for `python -m src.security`."""
    parser = argparse.ArgumentParser(
        prog="python -m src.security",
        description="Scan repository files, staged diffs, and git history for hygiene violations.",
    )
    parser.add_argument(
        "--staged", action="store_true", help="Scan staged paths and diff additions."
    )
    parser.add_argument("--files-only", action="store_true", help="Scan workspace files only.")
    parser.add_argument("--history", action="store_true", help="Scan git commit history only.")
    parser.add_argument("--scan", type=Path, default=None, help="Scan a specific file or folder.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run security scanner CLI and return POSIX exit code."""
    args = build_arg_parser().parse_args(argv)
    repo_root = Path.cwd().resolve()
    findings = _dedupe(
        run_security_audit(
            repo_root,
            staged=bool(args.staged),
            files_only=bool(args.files_only),
            history_only=bool(args.history),
            scan_path=args.scan,
        )
    )
    if findings:
        print(f"[SECURITY] Found {len(findings)} hygiene violation(s):", file=sys.stderr)
        for item in findings:
            print(f"  - {item.format_line()}", file=sys.stderr)
        return 1
    print("[SECURITY] Clean: zero secrets, local paths, or tracked runtime files found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

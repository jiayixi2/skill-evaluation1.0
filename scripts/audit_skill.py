#!/usr/bin/env python3
"""Read-only structural audit and SHA-256 snapshot for a filesystem Skill."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TEXT_SUFFIXES = {
    ".md", ".txt", ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx",
    ".json", ".yaml", ".yml", ".toml", ".sh", ".csv", ".tsv",
}
EXCLUDED_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache"}
MACHINE_PATH_PATTERNS = [
    ("macos-user-path", re.compile(r"/" + r"Users/")),
    ("linux-user-path", re.compile(r"/" + r"home/")),
    ("macos-app-path", re.compile(r"/" + r"Applications/")),
    ("windows-user-path", re.compile(r"[A-Za-z]:[\\/]" + r"Users[\\/]", re.I)),
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, list[str]]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, ["SKILL.md must start with YAML frontmatter delimited by ---"]
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None, ["SKILL.md frontmatter has no closing ---"]

    data: dict[str, str] = {}
    errors: list[str] = []
    for number, line in enumerate(lines[1:end], start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_-]*):[ \t]*(.*)", line)
        if not match:
            errors.append(f"Unsupported or multiline frontmatter at line {number}")
            continue
        key, value = match.groups()
        if key in data:
            errors.append(f"Duplicate frontmatter key: {key}")
            continue
        data[key] = value.strip().strip("\"'")
    return data, errors


def audit(root: Path) -> dict[str, Any]:
    issues: list[dict[str, str]] = []
    files: list[dict[str, Any]] = []

    def add(severity: str, code: str, path: str, message: str) -> None:
        issues.append({
            "severity": severity, "code": code, "path": path, "message": message,
        })

    skill_file = root / "SKILL.md"
    metadata: dict[str, str] = {}
    if not skill_file.is_file():
        add("error", "missing-skill", "SKILL.md", "Required SKILL.md is missing")
    else:
        try:
            text = skill_file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = ""
            add("error", "encoding", "SKILL.md", "SKILL.md must be valid UTF-8")
        if text:
            parsed, errors = parse_frontmatter(text)
            for message in errors:
                add("error", "frontmatter", "SKILL.md", message)
            metadata = parsed or {}
            extra = sorted(set(metadata) - {"name", "description"})
            for key in extra:
                add("error", "frontmatter-key", "SKILL.md", f"Unsupported key: {key}")
            for key in ("name", "description"):
                if not metadata.get(key):
                    add("error", "frontmatter-required", "SKILL.md", f"Missing non-empty {key}")
            name = metadata.get("name", "")
            if name and (len(name) >= 64 or not NAME_RE.fullmatch(name)):
                add("error", "invalid-name", "SKILL.md", "Use lowercase kebab-case under 64 characters")
            if name and name != root.name:
                add("warning", "name-directory", "SKILL.md", f"name {name!r} differs from directory {root.name!r}")
            description = metadata.get("description", "")
            if description and len(description) < 40:
                add("warning", "short-description", "SKILL.md", "Description may not state concrete trigger contexts")

    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part in EXCLUDED_DIRS for part in relative.parts):
            continue
        rel = relative.as_posix()
        if path.is_symlink():
            add("warning", "symlink", rel, "Symlink excluded from snapshot; verify its target and portability")
            continue
        if path.is_dir():
            continue
        if not path.is_file():
            add("warning", "special-file", rel, "Non-regular file excluded from snapshot")
            continue
        try:
            files.append({"path": rel, "bytes": path.stat().st_size, "sha256": sha256_file(path)})
        except OSError as exc:
            add("error", "read-failure", rel, str(exc))
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            add("warning", "text-encoding", rel, "Text-like file is not valid UTF-8")
            continue
        for code, pattern in MACHINE_PATH_PATTERNS:
            if pattern.search(content):
                add("warning", code, rel, "Possible machine-specific absolute path; use runtime-resolved resources")

    errors = sum(issue["severity"] == "error" for issue in issues)
    warnings = sum(issue["severity"] == "warning" for issue in issues)
    return {
        "schema_version": 1,
        "audit_kind": "static-only",
        "target": str(root),
        "metadata": metadata,
        "status": "fail" if errors else "warn" if warnings else "pass",
        "summary": {"files": len(files), "errors": errors, "warnings": warnings},
        "issues": issues,
        "files": files,
        "limitations": [
            "Static structure and text checks do not prove runtime quality or security.",
            "Hashes identify this snapshot; excluded VCS metadata, caches and symlinks are not hashed.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="Skill directory to inspect without modifying it")
    parser.add_argument("--output", type=Path, help="JSON output path; must be outside the target directory")
    args = parser.parse_args()
    root = args.target.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"Target is not a directory: {root}")
    if args.output:
        output = args.output.expanduser().resolve()
        if output == root or root in output.parents:
            parser.error("--output must be outside the target Skill directory")
    else:
        output = None

    result = audit(root)
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    print(
        f"Static audit: {result['status']} "
        f"({result['summary']['errors']} errors, {result['summary']['warnings']} warnings)",
        file=sys.stderr,
    )
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())

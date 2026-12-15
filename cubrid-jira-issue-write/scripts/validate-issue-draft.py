#!/usr/bin/env python3
"""Validate a CUBRID JIRA Markdown issue draft for structure, portability, and text rules."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

FILENAME_KEY_RE = re.compile(r"^([A-Z][A-Z0-9]*-[0-9]+)(?=[_.-]|$)")
JUST_CMD_RE = re.compile(r"\bjust\s+\w")
PERSONAL_TOOL_RE = re.compile(
    r"(?<![\w-])(cubrid-ci(?:-watch)?|cubrid-tcc|cubrid-tcr|cubrid-pr-flow|"
    r"cubrid-static-check|work-tracker|failure-tracker)(?![\w-])"
)
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
INLINE_HANGUL_RE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)([가-힣ㄱ-ㅎㅏ-ㅣ])")
PRIVATE_HOSTS = {"dev2.baboon-rudd.ts.net"}
URL_PATTERN = re.compile(r"""(?:[a-z][a-z0-9+.-]*:)?//[^\s<>\"'`()\[\]{}]+""", re.IGNORECASE)

BMP_EMOJI_CODEPOINTS = frozenset(
    {
        0x20E3,
        0x231A,
        0x231B,
        0x23E9,
        0x23EA,
        0x23EB,
        0x23EC,
        0x23F0,
        0x23F3,
        0x25AA,
        0x25AB,
        0x25B6,
        0x25C0,
        0x25FB,
        0x25FC,
        0x25FD,
        0x25FE,
        0x2B05,
        0x2B06,
        0x2B07,
        0x2B1B,
        0x2B1C,
        0x2B50,
        0x2B55,
        0x3030,
        0x303D,
        0x3297,
        0x3299,
        0xFE0F,
    }
)

REQUIRED_STRUCTURE = (
    ("H1 title (`# ...`)", re.compile(r"^# \S")),
    ("one-line summary (`**한 줄 요약**:`)", re.compile(r"^\*\*한 줄 요약\*\*:")),
    ("`## Issue Triage`", re.compile(r"^## Issue Triage\s*$")),
    ("`**이슈 수행 목적**:`", re.compile(r"^\*\*이슈 수행 목적\*\*:")),
    ("`**이슈 수행 이유**:`", re.compile(r"^\*\*이슈 수행 이유\*\*:")),
    ("`**영향**:`", re.compile(r"^\*\*영향\*\*:")),
    ("`**이슈 수행 방안**:`", re.compile(r"^\*\*이슈 수행 방안\*\*:")),
    ("horizontal rule (`---`)", re.compile(r"^---\s*$")),
    ("`## Description`", re.compile(r"^## Description\s*$")),
)
AI_CONTEXT_RE = re.compile(r"^## AI-Generated Context\b")


def read_utf8(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        print(f"{path}: error: cannot read UTF-8 file: {exc}", file=sys.stderr)
        return None


def iter_outside_fences(lines: list[str]):
    fence_char = ""
    fence_len = 0
    for idx, line in enumerate(lines, start=1):
        match = FENCE_RE.match(line)
        if match:
            token = match.group(1)
            if not fence_char:
                fence_char = token[0]
                fence_len = len(token)
                continue
            if token[0] == fence_char and len(token) >= fence_len and line.strip() == token:
                fence_char = ""
                fence_len = 0
                continue
        if not fence_char:
            yield idx, line


def check_shared_links(issue_file: Path, supporting: list[Path], contents: dict[Path, str]) -> bool:
    checker = Path(__file__).resolve().parent.parent.parent / "cubrid-common" / "scripts" / "check-shared-links.py"
    files = [issue_file, *supporting]
    if checker.is_file():
        proc = subprocess.run(
            [sys.executable, str(checker), *(str(p) for p in files)],
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            if proc.stderr:
                print(proc.stderr.rstrip(), file=sys.stderr)
            if proc.stdout:
                print(proc.stdout.rstrip(), file=sys.stderr)
            return False
        return True

    valid = True
    for path in files:
        for line_no, line in enumerate(contents[path].splitlines(), start=1):
            for match in URL_PATTERN.finditer(line):
                url = match.group().rstrip(".,;!?")
                try:
                    hostname = urlsplit(url).hostname
                except ValueError:
                    continue
                if hostname and hostname.rstrip(".").lower() in PRIVATE_HOSTS:
                    print(
                        f"{path}:{line_no}: error: personal viewing URL uses {hostname}",
                        file=sys.stderr,
                    )
                    valid = False
    return valid


def is_disallowed_char(ch: str) -> bool:
    cp = ord(ch)
    if cp > 0xFFFF:
        return True
    if 0x2600 <= cp <= 0x27BF:
        return True
    return cp in BMP_EMOJI_CODEPOINTS


def validate_issue(
    issue_file: Path,
    supporting: list[Path],
    expected_key: str | None,
    allow_partial: bool,
) -> int:
    contents: dict[Path, str] = {}
    for path in [issue_file, *supporting]:
        text = read_utf8(path)
        if text is None:
            return 1
        contents[path] = text

    errors: list[str] = []
    warnings: list[str] = []

    if expected_key is not None:
        match = FILENAME_KEY_RE.match(issue_file.name)
        if not match or match.group(1) != expected_key:
            found = match.group(1) if match else "<none>"
            errors.append(
                f"{issue_file}: error: filename leading key {found!r} does not match expected key {expected_key!r}"
            )

    if not check_shared_links(issue_file, supporting, contents):
        errors.append(f"{issue_file}: error: shared link check failed")

    lines = contents[issue_file].splitlines()

    for line_no, line in enumerate(lines, start=1):
        for ch in line:
            if is_disallowed_char(ch):
                errors.append(
                    f"{issue_file}:{line_no}: error: disallowed non-BMP or emoji character U+{ord(ch):04X} ({ch!r})"
                )
                break
        if JUST_CMD_RE.search(line):
            errors.append(
                f"{issue_file}:{line_no}: error: personal `just` command is not portable in shared JIRA text"
            )
        for tool_match in PERSONAL_TOOL_RE.finditer(line):
            warnings.append(
                f"{issue_file}:{line_no}: warning: personal tool mention `{tool_match.group(1)}` "
                "(reframe as official product/CI behavior or label as a non-official example verifier)"
            )

    outside_lines = list(iter_outside_fences(lines))
    for line_no, line in outside_lines:
        if AI_CONTEXT_RE.match(line):
            errors.append(
                f"{issue_file}:{line_no}: error: remove obsolete `## AI-Generated Context` heading"
            )

    if not allow_partial:
        for label, pattern in REQUIRED_STRUCTURE:
            if not any(pattern.match(line) for _, line in outside_lines):
                errors.append(f"{issue_file}: error: missing required structure element: {label}")

    hangul_hits: list[tuple[int, str, bool]] = []
    for line_no, line in outside_lines:
        for match in INLINE_HANGUL_RE.finditer(line):
            span = match.group(1)
            ends_brace = span.endswith(("}", ")"))
            hangul_hits.append((line_no, span, ends_brace))

    if hangul_hits:
        sample = ", ".join(
            f"L{ln} (`{span}`{' [brace/paren]' if brace else ''})"
            for ln, span, brace in hangul_hits[:5]
        )
        suffix = f" (+{len(hangul_hits) - 5} more)" if len(hangul_hits) > 5 else ""
        warnings.append(
            f"{issue_file}: warning: {len(hangul_hits)} inline code span(s) directly followed by Hangul "
            f"(may trigger cubrid-jira Jira Wiki marker-spacing lint): {sample}{suffix}"
        )

    for warning in warnings:
        print(warning, file=sys.stderr)
    for error in errors:
        print(error, file=sys.stderr)

    if errors:
        return 1

    print(f"Issue draft validation passed ({len(warnings)} warnings).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("issue_file", metavar="ISSUE_FILE", type=Path)
    parser.add_argument("--key", dest="expected_key", help="Expected leading JIRA key (e.g. CBRD-12345)")
    parser.add_argument(
        "--supporting",
        metavar="FILE",
        type=Path,
        nargs="*",
        default=[],
        help="Additional shared supporting files to check for personal URLs",
    )
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="Skip required opening-section structure checks",
    )
    args = parser.parse_args()
    return validate_issue(args.issue_file, args.supporting, args.expected_key, args.allow_partial)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Deterministic triage, Space matching, and state tracking for cubrid-pr-patrol."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

TARGET_CODES: frozenset[str] = frozenset({"ci_failed", "lint_failed", "ci_stalled"})
CODE_PRIORITY: dict[str, int] = {
    "ci_failed": 0,
    "lint_failed": 1,
    "ci_stalled": 2,
}
DEFAULT_COOLDOWN_SEC = 2700
DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_MAX_NEW = 2
DEFAULT_MAX_ACTIVE = 4

_RERUN_CMD_RE = re.compile(r"/run\s+rerun\s+(\d+)")
_REVIEW_LABEL_RE = re.compile(r"(?i)(?:^|[-_])review(?:$|[-_])")
_BUSY_STATUSES = frozenset({"working", "busy_bg"})


def default_state_path() -> Path:
    """Resolve the persistent patrol state file path."""
    override = os.environ.get("CUBRID_PR_PATROL_STATE", "").strip()
    if override:
        return Path(override).expanduser()
    xdg_state = os.environ.get("XDG_STATE_HOME", "").strip()
    base = Path(xdg_state).expanduser() if xdg_state else Path.home() / ".local" / "state"
    return base / "herdr-commander" / "pr-patrol-state.json"


def empty_state() -> dict[str, Any]:
    """Return a fresh patrol state structure."""
    return {"schema_version": 1, "tracked": {}}


def load_state(path: Path) -> dict[str, Any]:
    """Load patrol state JSON from disk, returning empty state if missing."""
    if not path.exists():
        return empty_state()
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return empty_state()
    tracked = raw.get("tracked")
    if not isinstance(tracked, dict):
        tracked = {}
    return {
        "schema_version": int(raw.get("schema_version") or 1),
        "tracked": tracked,
    }


def save_state(path: Path, state: dict[str, Any]) -> None:
    """Atomically persist patrol state JSON to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".pr-patrol-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def extract_target_codes(item: dict[str, Any]) -> list[str]:
    """Return sorted target failure codes present in an action item."""
    req = item.get("required_codes") or []
    return sorted({str(code) for code in req if code in TARGET_CODES})


def extract_run_id(item: dict[str, Any]) -> str | None:
    """Extract the failing CI run ID from recommended_commands or ci.run_id."""
    for cmd in item.get("recommended_commands") or []:
        m = _RERUN_CMD_RE.search(str(cmd))
        if m:
            return m.group(1)
    ci = item.get("ci")
    if isinstance(ci, dict) and ci.get("run_id") is not None:
        return str(ci["run_id"])
    return None


def build_signature(item: dict[str, Any]) -> str:
    """Compute deduplication signature scoped to target failure codes and run/PR ID."""
    codes = extract_target_codes(item)
    run_id = extract_run_id(item)
    code_part = ",".join(codes)
    if run_id:
        return f"{code_part}|run:{run_id}"
    return f"{code_part}|pr:{item['pr']}"


def is_review_space_label(label: str | None) -> bool:
    """Return True for dedicated review Space labels such as `<TICKET>-pr-<N>-review` or `PR-<N>-review`."""
    cleaned = (label or "").strip()
    return bool(cleaned and _REVIEW_LABEL_RE.search(cleaned))


def expected_space_label(cbrd: str | None, pr: int | str) -> str:
    """Return canonical Herdr Space label for a PR."""
    clean_cbrd = (cbrd or "").strip()
    if clean_cbrd:
        return f"{clean_cbrd}-pr-{pr}"
    return f"PR-{pr}"


def _workspace_is_blocked(ws: dict[str, Any]) -> bool:
    primary = ws.get("primary_pane") or {}
    sub = ws.get("sub_tabs") or {}
    return primary.get("effective_status") == "blocked" or bool(sub.get("any_blocked"))


def _workspace_is_busy(ws: dict[str, Any]) -> bool:
    primary = ws.get("primary_pane") or {}
    sub = ws.get("sub_tabs") or {}
    return primary.get("effective_status") in _BUSY_STATUSES or bool(sub.get("any_working"))


def _workspace_summary(ws: dict[str, Any], match_reason: str | None = None) -> dict[str, Any]:
    primary = ws.get("primary_pane") or {}
    sub = ws.get("sub_tabs") or {}
    summary: dict[str, Any] = {
        "workspace_id": ws.get("workspace_id"),
        "label": ws.get("label"),
        "primary_tab_id": ws.get("primary_tab_id"),
        "primary_tab_label": ws.get("primary_tab_label"),
        "pane_id": primary.get("pane_id"),
        "cwd": primary.get("cwd"),
        "effective_status": primary.get("effective_status"),
        "any_working": bool(sub.get("any_working")),
        "any_blocked": bool(sub.get("any_blocked")),
        "blocked_panes": sub.get("blocked_panes") or [],
    }
    if match_reason is not None:
        summary["match_reason"] = match_reason
    return summary


def match_workspace(
    item: dict[str, Any],
    workspaces: list[dict[str, Any]],
    multi_pr_cbrds: set[str],
) -> tuple[dict[str, Any] | None, str | None]:
    """Find the Herdr Space responsible for a PR using strict priority rules."""
    candidates = [
        ws
        for ws in workspaces
        if not ws.get("is_self")
        and not ws.get("deleted_hint")
        and not is_review_space_label(str(ws.get("label") or ""))
    ]
    pr = item["pr"]
    cbrd = (item.get("cbrd") or "").strip()
    expected_label = expected_space_label(cbrd, pr).lower()
    pr_pattern = re.compile(rf"(?i)(?:^|[-_])pr-{re.escape(str(pr))}(?:$|[-_])")

    # Priority 1a: Exact canonical label match
    for ws in candidates:
        label = str(ws.get("label") or "").strip()
        if label.lower() == expected_label:
            return ws, "exact_label"

    # Priority 1b: Label contains pr-<N> token
    for ws in candidates:
        label = str(ws.get("label") or "").strip()
        if pr_pattern.search(label):
            return ws, "pr_number_in_label"

    # Priority 2: Unique CBRD ticket fallback (label or primary cwd basename)
    if cbrd and cbrd.upper() not in multi_pr_cbrds:
        cbrd_lower = cbrd.lower()
        for ws in candidates:
            label = str(ws.get("label") or "").strip()
            if label.lower() == cbrd_lower:
                return ws, "ticket_label"
        for ws in candidates:
            cwd = str((ws.get("primary_pane") or {}).get("cwd") or "").strip()
            if cwd and Path(cwd).name.lower() == cbrd_lower:
                return ws, "ticket_cwd"

    return None, None


def _compute_multi_pr_cbrds(
    failing_items: list[dict[str, Any]],
    tracked: dict[str, Any],
) -> set[str]:
    """Identify CBRD tickets shared by multiple PRs so ticket-only matching stays safe."""
    cbrd_to_keys: dict[str, set[str]] = {}
    for item in failing_items:
        cbrd = (item.get("cbrd") or "").strip().upper()
        if cbrd:
            cbrd_to_keys.setdefault(cbrd, set()).add(str(item["key"]))
    for pr_key, entry in tracked.items():
        if not isinstance(entry, dict) or entry.get("status") != "active":
            continue
        cbrd = str(entry.get("cbrd") or "").strip().upper()
        if cbrd:
            cbrd_to_keys.setdefault(cbrd, set()).add(str(pr_key))
    return {cbrd for cbrd, keys in cbrd_to_keys.items() if len(keys) > 1}


def _item_sort_key(item: dict[str, Any]) -> tuple[bool, int, int]:
    codes = extract_target_codes(item)
    best_prio = min(CODE_PRIORITY[c] for c in codes)
    return (bool(item.get("draft")), best_prio, int(item["pr"]))


def _item_summary(
    item: dict[str, Any],
    *,
    codes: list[str],
    signature: str,
    run_id: str | None,
) -> dict[str, Any]:
    return {
        "key": item["key"],
        "repo": item.get("repo"),
        "pr": item["pr"],
        "cbrd": item.get("cbrd"),
        "draft": bool(item.get("draft")),
        "title": item.get("title"),
        "url": item.get("url"),
        "ci_state": item.get("ci_state"),
        "target_codes": codes,
        "signature": signature,
        "run_id": run_id,
        "expected_space_label": expected_space_label(item.get("cbrd"), item["pr"]),
        "recommended_commands": item.get("recommended_commands") or [],
        "recommended_texts": item.get("recommended_texts") or [],
    }


def _collect_warnings(action_meta: dict[str, Any]) -> list[str]:
    warnings: list[str] = [str(w) for w in (action_meta.get("warnings") or [])]
    sources = action_meta.get("sources") or {}
    for name, src in sources.items():
        if isinstance(src, dict):
            if src.get("ok") is False or int(src.get("errors") or 0) > 0:
                err = src.get("error") or f"errors={src.get('errors')}"
                warnings.append(f"source:{name}: {err}")
    return warnings


def plan_patrol_tick(
    action_data: dict[str, Any],
    spaces_data: dict[str, Any],
    state: dict[str, Any],
    *,
    now: float,
    cooldown_sec: int = DEFAULT_COOLDOWN_SEC,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    max_new: int = DEFAULT_MAX_NEW,
    max_active: int = DEFAULT_MAX_ACTIVE,
) -> dict[str, Any]:
    """Compute a deterministic patrol action plan from live PR and Herdr snapshots."""
    action_payload = action_data.get("data") or {}
    action_meta = action_payload.get("meta") or {}
    all_items: list[dict[str, Any]] = list(action_payload.get("items") or [])
    workspaces: list[dict[str, Any]] = list((spaces_data.get("data") or {}).get("workspaces") or [])
    tracked: dict[str, Any] = dict(state.get("tracked") or {})

    failing_items = [item for item in all_items if extract_target_codes(item)]
    failing_items.sort(key=_item_sort_key)
    multi_pr_cbrds = _compute_multi_pr_cbrds(failing_items, tracked)

    live_ws_by_id = {
        str(ws["workspace_id"]): ws
        for ws in workspaces
        if ws.get("workspace_id") and not ws.get("is_self") and not ws.get("deleted_hint")
    }

    # Pre-match all failing items so concurrent active patrol spaces are counted accurately.
    matched_by_key: dict[str, tuple[dict[str, Any] | None, str | None]] = {}
    active_ws_ids: set[str] = set()

    for pr_key, entry in tracked.items():
        if not isinstance(entry, dict) or entry.get("status") != "active":
            continue
        ws_id = entry.get("workspace_id")
        if ws_id and str(ws_id) in live_ws_by_id and _workspace_is_busy(live_ws_by_id[str(ws_id)]):
            active_ws_ids.add(str(ws_id))

    for item in failing_items:
        ws, reason = match_workspace(item, workspaces, multi_pr_cbrds)
        matched_by_key[str(item["key"])] = (ws, reason)
        if ws is not None and _workspace_is_busy(ws) and ws.get("workspace_id"):
            active_ws_ids.add(str(ws["workspace_id"]))

    buckets: dict[str, list[dict[str, Any]]] = {
        "escalate_blocked": [],
        "skip_busy": [],
        "escalate_circuit_breaker": [],
        "skip_cooldown": [],
        "dispatch_existing": [],
        "spawn_new": [],
        "deferred_cap": [],
        "resolved": [],
        "force_merge_ready": [],
        "force_merge_held": [],
        "force_merge_requested": [],
    }

    new_count = 0
    active_count = len(active_ws_ids)
    failing_keys: set[str] = set()
    for item in all_items:
        req_codes = set(item.get("required_codes") or [])
        wait_texts = " ".join(str(t) for t in (item.get("wait_texts") or []))
        if item.get("merge_state") == "force_merge_requested" or "강제 머지 대기" in wait_texts:
            buckets["force_merge_requested"].append(_item_summary(
                item, codes=["force_merge_requested"], signature=f"force_merge_requested|pr:{item['pr']}", run_id=extract_run_id(item),
            ))
            continue
        if "force_merge_held" in req_codes:
            buckets["force_merge_held"].append(_item_summary(
                item, codes=["force_merge_held"], signature=f"force_merge_held|pr:{item['pr']}", run_id=extract_run_id(item),
            ))
            continue
        if item.get("merge_state") == "force_merge_ready" or "force_merge_ready" in req_codes:
            buckets["force_merge_ready"].append(_item_summary(
                item, codes=["force_merge_ready"], signature=f"force_merge_ready|pr:{item['pr']}", run_id=extract_run_id(item),
            ))
            continue
    skip_fm_keys = {
        e["key"]
        for b in ("force_merge_requested", "force_merge_held", "force_merge_ready")
        for e in buckets[b]
    }
    failing_items = [item for item in failing_items if str(item["key"]) not in skip_fm_keys]
    failing_keys = {str(item["key"]) for item in failing_items}

    for item in failing_items:
        pr_key = str(item["key"])
        codes = extract_target_codes(item)
        run_id = extract_run_id(item)
        sig = build_signature(item)
        summary = _item_summary(item, codes=codes, signature=sig, run_id=run_id)
        ws, match_reason = matched_by_key[pr_key]
        if ws is not None:
            summary["workspace"] = _workspace_summary(ws, match_reason)

        entry = tracked.get(pr_key)
        if isinstance(entry, dict):
            summary["state"] = {
                "status": entry.get("status"),
                "attempts": int(entry.get("attempts") or 0),
                "total_dispatches": int(entry.get("total_dispatches") or 0),
                "last_dispatched_at": float(entry.get("last_dispatched_at") or 0),
                "signature": entry.get("signature"),
            }

        if ws is not None and _workspace_is_blocked(ws):
            buckets["escalate_blocked"].append(summary)
            continue

        if ws is not None and _workspace_is_busy(ws):
            buckets["skip_busy"].append(summary)
            continue

        if isinstance(entry, dict) and entry.get("status") == "active":
            same_sig = entry.get("signature") == sig
            attempts = int(entry.get("attempts") or 0)
            total_dispatches = int(entry.get("total_dispatches") or 0)
            last_dispatched_at = float(entry.get("last_dispatched_at") or 0)

            if same_sig and attempts >= max_attempts:
                summary["breaker_reason"] = f"same_signature_attempts>={max_attempts}"
                buckets["escalate_circuit_breaker"].append(summary)
                continue

            if total_dispatches >= max_attempts * 2:
                summary["breaker_reason"] = f"total_dispatches>={max_attempts * 2}"
                buckets["escalate_circuit_breaker"].append(summary)
                continue

            elapsed = now - last_dispatched_at
            if same_sig and last_dispatched_at > 0 and elapsed < cooldown_sec:
                summary["cooldown_remaining_sec"] = int(round(cooldown_sec - elapsed))
                buckets["skip_cooldown"].append(summary)
                continue

        if ws is not None:
            buckets["dispatch_existing"].append(summary)
            ws_id = ws.get("workspace_id")
            if ws_id:
                active_ws_ids.add(str(ws_id))
                active_count = len(active_ws_ids)
            continue

        if new_count < max_new and active_count < max_active:
            new_count += 1
            active_count += 1
            buckets["spawn_new"].append(summary)
        else:
            summary["defer_reason"] = (
                "max_new_per_tick" if new_count >= max_new else "max_active_patrol"
            )
            buckets["deferred_cap"].append(summary)

    for pr_key, entry in sorted(tracked.items()):
        if not isinstance(entry, dict) or entry.get("status") != "active":
            continue
        if pr_key not in failing_keys:
            ws_id = entry.get("workspace_id")
            ws = live_ws_by_id.get(str(ws_id)) if ws_id else None
            resolved_entry: dict[str, Any] = {
                "pr_key": pr_key,
                "pr": entry.get("pr"),
                "repo": entry.get("repo"),
                "cbrd": entry.get("cbrd"),
                "workspace_id": ws_id,
                "workspace_label": entry.get("workspace_label"),
                "cwd": entry.get("cwd"),
                "total_dispatches": int(entry.get("total_dispatches") or 0),
                "workspace_live": ws is not None,
            }
            if ws is not None:
                resolved_entry["workspace"] = _workspace_summary(ws)
            buckets["resolved"].append(resolved_entry)

    counts = {k: len(v) for k, v in buckets.items()}
    counts["total_action_items"] = len(all_items)
    counts["target_failing_items"] = len(failing_items)
    counts["active_patrol_spaces"] = active_count

    return {
        "meta": {
            "now": now,
            "age_seconds": action_meta.get("age_seconds"),
            "generated_at": action_meta.get("generated_at"),
            "daemon_warnings": _collect_warnings(action_meta),
            "multi_pr_cbrds": sorted(multi_pr_cbrds),
            "limits": {
                "cooldown_sec": cooldown_sec,
                "max_attempts": max_attempts,
                "max_new": max_new,
                "max_active": max_active,
            },
        },
        "counts": counts,
        **buckets,
    }


def record_dispatch_in_state(
    state: dict[str, Any],
    *,
    pr_key: str,
    pr: int,
    repo: str,
    cbrd: str | None,
    codes: list[str],
    signature: str,
    head_sha: str | None,
    run_id: str | None,
    workspace_id: str,
    workspace_label: str,
    cwd: str,
    now: float,
) -> dict[str, Any]:
    """Update state after dispatching or spawning a Space Lead for a PR."""
    tracked = state.setdefault("tracked", {})
    prev = tracked.get(pr_key)
    if isinstance(prev, dict) and prev.get("status") == "active" and prev.get("signature") == signature:
        attempts = int(prev.get("attempts") or 0) + 1
    else:
        attempts = 1
    prev_total = int(prev.get("total_dispatches") or 0) if isinstance(prev, dict) else 0
    total_dispatches = prev_total + 1

    entry = {
        "pr_key": pr_key,
        "pr": pr,
        "repo": repo,
        "cbrd": (cbrd or "").strip() or None,
        "codes": sorted(set(codes)),
        "signature": signature,
        "head_sha": head_sha or None,
        "run_id": run_id or None,
        "workspace_id": workspace_id,
        "workspace_label": workspace_label,
        "cwd": cwd,
        "attempts": attempts,
        "total_dispatches": total_dispatches,
        "last_dispatched_at": now,
        "status": "active",
        "resolved_at": None,
        "resolved_reason": None,
    }
    tracked[pr_key] = entry
    return entry


def mark_resolved_in_state(
    state: dict[str, Any],
    *,
    pr_key: str,
    reason: str | None,
    now: float,
) -> dict[str, Any] | None:
    """Mark an active tracked PR as resolved."""
    tracked = state.setdefault("tracked", {})
    entry = tracked.get(pr_key)
    if not isinstance(entry, dict):
        return None
    entry["status"] = "resolved"
    entry["resolved_at"] = now
    entry["resolved_reason"] = reason or "ci_cleared"
    return entry


def reset_in_state(
    state: dict[str, Any],
    *,
    pr_key: str | None = None,
    pr: int | None = None,
    drop: bool = False,
) -> list[str]:
    """Reset cooldown and circuit-breaker counters for matching PR keys."""
    tracked = state.setdefault("tracked", {})
    matched_keys: list[str] = []
    for key, entry in list(tracked.items()):
        if not isinstance(entry, dict):
            continue
        if pr_key and key == pr_key:
            matched_keys.append(key)
        elif pr is not None and int(entry.get("pr") or -1) == pr:
            matched_keys.append(key)

    for key in matched_keys:
        if drop:
            del tracked[key]
        else:
            entry = tracked[key]
            entry["attempts"] = 0
            entry["total_dispatches"] = 0
            entry["last_dispatched_at"] = 0
            entry["status"] = "active"
            entry["resolved_at"] = None
            entry["resolved_reason"] = None
    return matched_keys


def format_rotate_note(state: dict[str, Any]) -> str:
    """Build a compact handoff note so a rotated Commander pane resumes /cubrid-pr-patrol."""
    tracked = state.get("tracked") or {}
    active: list[dict[str, Any]] = []
    for key in sorted(tracked):
        entry = tracked[key]
        if isinstance(entry, dict) and entry.get("status") == "active":
            active.append(entry)

    lines = [
        "ACTIVE_SKILL: /cubrid-pr-patrol",
        "After /hcmd-init reconciliation and `hcmd rotate --ack <old_pane_id> --json`, "
        "immediately resume `/cubrid-pr-patrol` foreground loop (do NOT fall back to read-only `/hcmd-auto-serve`).",
    ]
    if active:
        lines.append(f"Active tracked failing PRs ({len(active)}):")
        for entry in active[:12]:
            cbrd = entry.get("cbrd") or "-"
            ws_label = entry.get("workspace_label") or "-"
            ws_id = entry.get("workspace_id") or "-"
            attempts = int(entry.get("attempts") or 0)
            total = int(entry.get("total_dispatches") or 0)
            codes = ",".join(entry.get("codes") or [])
            lines.append(
                f"- {entry.get('pr_key')} ({cbrd}) -> {ws_label} ({ws_id}) "
                f"[{codes}; attempts={attempts}, total={total}]"
            )
    else:
        lines.append("Active tracked failing PRs: none.")
    return "\n".join(lines)


def _run_json_command(cmd: list[str]) -> tuple[int, dict[str, Any] | None, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    stdout = proc.stdout.strip()
    stderr = proc.stderr.strip()
    if proc.returncode != 0:
        return proc.returncode, None, stderr or stdout
    try:
        return 0, json.loads(stdout), stderr
    except json.JSONDecodeError as exc:
        return 1, None, f"Invalid JSON from {' '.join(cmd)}: {exc}"


def _cmd_scan(args: argparse.Namespace) -> int:
    now = float(args.now) if args.now is not None else time.time()
    state_path = Path(args.state_file).expanduser() if args.state_file else default_state_path()

    if args.action_json:
        action_data = json.loads(Path(args.action_json).read_text(encoding="utf-8"))
    else:
        rc, action_data, err = _run_json_command(
            ["my-cubrid-prs", "action", "--no-fallback", "--compact", "--json"]
        )
        if rc == 75:
            out = {
                "ok": False,
                "error": {
                    "code": "DAEMON_UNAVAILABLE",
                    "message": "my-cubrid-prs daemon (http://192.168.4.2:8771/) is not responding.",
                    "details": err,
                },
            }
            print(json.dumps(out, ensure_ascii=False))
            return 75
        if rc != 0 or action_data is None:
            out = {
                "ok": False,
                "error": {
                    "code": "MY_CUBRID_PRS_FAILED",
                    "message": err or f"my-cubrid-prs exited with {rc}",
                },
            }
            print(json.dumps(out, ensure_ascii=False))
            return rc or 1

    if args.spaces_json:
        spaces_data = json.loads(Path(args.spaces_json).read_text(encoding="utf-8"))
    else:
        rc, spaces_data, err = _run_json_command(
            ["hcmd", "status", "--workers-only", "--verify-busy", "--json"]
        )
        if rc != 0 or spaces_data is None:
            out = {
                "ok": False,
                "error": {
                    "code": "HCMD_STATUS_FAILED",
                    "message": err or f"hcmd status exited with {rc}",
                },
            }
            print(json.dumps(out, ensure_ascii=False))
            return rc or 1

    state = load_state(state_path)
    plan = plan_patrol_tick(
        action_data,
        spaces_data,
        state,
        now=now,
        cooldown_sec=args.cooldown_sec,
        max_attempts=args.max_attempts,
        max_new=args.max_new,
        max_active=args.max_active,
    )
    out = {
        "ok": True,
        "command": "scan",
        "state_file": str(state_path),
        "data": plan,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0


def _cmd_record_dispatch(args: argparse.Namespace) -> int:
    now = float(args.now) if args.now is not None else time.time()
    state_path = Path(args.state_file).expanduser() if args.state_file else default_state_path()
    state = load_state(state_path)
    codes = [c.strip() for c in (args.codes or "").split(",") if c.strip()]
    entry = record_dispatch_in_state(
        state,
        pr_key=args.pr_key,
        pr=args.pr,
        repo=args.repo,
        cbrd=args.cbrd,
        codes=codes,
        signature=args.signature,
        head_sha=args.head_sha,
        run_id=args.run_id,
        workspace_id=args.workspace_id,
        workspace_label=args.workspace_label,
        cwd=args.cwd,
        now=now,
    )
    save_state(state_path, state)
    print(json.dumps({"ok": True, "command": "record-dispatch", "state_file": str(state_path), "entry": entry}, ensure_ascii=False))
    return 0


def _cmd_mark_resolved(args: argparse.Namespace) -> int:
    now = float(args.now) if args.now is not None else time.time()
    state_path = Path(args.state_file).expanduser() if args.state_file else default_state_path()
    state = load_state(state_path)
    entry = mark_resolved_in_state(state, pr_key=args.pr_key, reason=args.reason, now=now)
    if entry is not None:
        save_state(state_path, state)
    print(
        json.dumps(
            {
                "ok": True,
                "command": "mark-resolved",
                "found": entry is not None,
                "state_file": str(state_path),
                "entry": entry,
            },
            ensure_ascii=False,
        )
    )
    return 0


def _cmd_reset(args: argparse.Namespace) -> int:
    if not args.pr_key and args.pr is None:
        print(json.dumps({"ok": False, "error": {"code": "USAGE", "message": "Provide --pr-key or --pr"}}))
        return 2
    state_path = Path(args.state_file).expanduser() if args.state_file else default_state_path()
    state = load_state(state_path)
    matched = reset_in_state(state, pr_key=args.pr_key, pr=args.pr, drop=args.drop)
    if matched:
        save_state(state_path, state)
    print(
        json.dumps(
            {
                "ok": True,
                "command": "reset",
                "matched": matched,
                "dropped": bool(args.drop),
                "state_file": str(state_path),
            },
            ensure_ascii=False,
        )
    )
    return 0


def _cmd_rotate_note(args: argparse.Namespace) -> int:
    state_path = Path(args.state_file).expanduser() if args.state_file else default_state_path()
    state = load_state(state_path)
    print(format_rotate_note(state))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Deterministic state & triage helper for cubrid-pr-patrol.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="Scan my-cubrid-prs action items and match against live Herdr Spaces.")
    p_scan.add_argument("--state-file", default=None)
    p_scan.add_argument("--action-json", default=None, help="Fixture JSON file replacing my-cubrid-prs output.")
    p_scan.add_argument("--spaces-json", default=None, help="Fixture JSON file replacing hcmd status output.")
    p_scan.add_argument("--cooldown-sec", type=int, default=DEFAULT_COOLDOWN_SEC)
    p_scan.add_argument("--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS)
    p_scan.add_argument("--max-new", type=int, default=DEFAULT_MAX_NEW)
    p_scan.add_argument("--max-active", type=int, default=DEFAULT_MAX_ACTIVE)
    p_scan.add_argument("--now", type=float, default=None)
    p_scan.add_argument("--json", action="store_true", help="Emit JSON output (default).")
    p_scan.add_argument("--pretty", action="store_true", help="Pretty-print JSON output.")
    p_scan.set_defaults(func=_cmd_scan)

    p_rec = sub.add_parser("record-dispatch", help="Record a dispatch or spawn into patrol state.")
    p_rec.add_argument("--pr-key", required=True)
    p_rec.add_argument("--pr", type=int, required=True)
    p_rec.add_argument("--repo", required=True)
    p_rec.add_argument("--cbrd", default=None)
    p_rec.add_argument("--codes", required=True)
    p_rec.add_argument("--signature", required=True)
    p_rec.add_argument("--head-sha", default=None)
    p_rec.add_argument("--run-id", default=None)
    p_rec.add_argument("--workspace-id", required=True)
    p_rec.add_argument("--workspace-label", required=True)
    p_rec.add_argument("--cwd", required=True)
    p_rec.add_argument("--state-file", default=None)
    p_rec.add_argument("--now", type=float, default=None)
    p_rec.set_defaults(func=_cmd_record_dispatch)

    p_res = sub.add_parser("mark-resolved", help="Mark a tracked PR as resolved.")
    p_res.add_argument("--pr-key", required=True)
    p_res.add_argument("--reason", default=None)
    p_res.add_argument("--state-file", default=None)
    p_res.add_argument("--now", type=float, default=None)
    p_res.set_defaults(func=_cmd_mark_resolved)

    p_rst = sub.add_parser("reset", help="Reset circuit-breaker and cooldown counters for a PR.")
    p_rst.add_argument("--pr-key", default=None)
    p_rst.add_argument("--pr", type=int, default=None)
    p_rst.add_argument("--drop", action="store_true")
    p_rst.add_argument("--state-file", default=None)
    p_rst.set_defaults(func=_cmd_reset)

    p_rot = sub.add_parser("rotate-note", help="Emit Commander rotation note for cubrid-pr-patrol.")
    p_rot.add_argument("--state-file", default=None)
    p_rot.set_defaults(func=_cmd_rotate_note)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

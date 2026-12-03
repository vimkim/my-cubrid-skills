import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
SCRIPT_PATH = SCRIPTS_DIR / "patrol_state.py"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import patrol_state as ps


def _make_item(
    pr: int,
    *,
    cbrd: str | None = None,
    draft: bool = False,
    required_codes: list[str] | None = None,
    optional_codes: list[str] | None = None,
    run_id: str | None = None,
    repo: str = "CUBRID/cubrid",
) -> dict:
    commands = [f"/run rerun {run_id}", "/run all"] if run_id else []
    return {
        "key": f"engine:{pr}" if repo == "CUBRID/cubrid" else f"tc:{pr}",
        "repo": repo,
        "pr": pr,
        "cbrd": cbrd,
        "draft": draft,
        "ci_state": "failed",
        "title": f"[{cbrd or 'NO-CBRD'}] PR {pr}",
        "required_codes": required_codes or [],
        "optional_codes": optional_codes or [],
        "recommended_commands": commands,
        "recommended_texts": [],
        "url": f"https://github.com/{repo}/pull/{pr}",
    }


def _make_ws(
    wid: str,
    label: str,
    *,
    cwd: str = "/home/vimkim/gh/cb/CBRD-00001",
    status: str = "idle",
    any_working: bool = False,
    any_blocked: bool = False,
    is_self: bool = False,
    deleted_hint: bool = False,
) -> dict:
    return {
        "workspace_id": wid,
        "label": label,
        "is_self": is_self,
        "deleted_hint": deleted_hint,
        "primary_tab_id": f"{wid}:t1",
        "primary_tab_label": f"1 lead [t1]",
        "primary_pane": {
            "pane_id": f"{wid}:p1",
            "cwd": cwd,
            "effective_status": status,
        },
        "sub_tabs": {
            "any_working": any_working,
            "any_blocked": any_blocked,
            "blocked_panes": [f"{wid}:p2"] if any_blocked else [],
        },
    }


def _wrap_action(items: list[dict], *, warnings: list[str] | None = None) -> dict:
    return {
        "schema_version": 1,
        "ok": True,
        "command": "action",
        "data": {
            "meta": {
                "generated_at": "2026-12-03T00:00:00Z",
                "age_seconds": 10,
                "warnings": warnings or [],
                "sources": {"github": {"ok": True}, "monitor": {"ok": True}, "approvals": {"errors": 0}},
            },
            "items": items,
        },
    }


def _wrap_spaces(workspaces: list[dict]) -> dict:
    return {"ok": True, "schema_version": 1, "data": {"workspaces": workspaces}}


class PatrolStateTest(unittest.TestCase):
    def test_filtering_and_priority_ordering(self) -> None:
        items = [
            _make_item(101, cbrd="CBRD-101", draft=True, required_codes=["ci_stalled"], run_id="1001"),
            _make_item(102, cbrd="CBRD-102", draft=True, required_codes=["ci_failed"], run_id="1002"),
            _make_item(103, cbrd="CBRD-103", draft=False, required_codes=["lint_failed"]),
            _make_item(104, cbrd="CBRD-104", draft=False, required_codes=["ci_failed"], run_id="1004"),
            _make_item(105, cbrd="CBRD-105", draft=False, required_codes=["unresolved_threads"]),
            _make_item(106, cbrd="CBRD-106", draft=False, required_codes=["merge_ready"]),
            _make_item(107, cbrd="CBRD-107", draft=False, required_codes=["changes_requested"]),
            _make_item(108, cbrd="CBRD-108", draft=True, required_codes=["draft_ready", "missing_review_request"]),
        ]
        plan = ps.plan_patrol_tick(
            _wrap_action(items),
            _wrap_spaces([]),
            ps.empty_state(),
            now=1000.0,
            max_new=10,
            max_active=10,
        )
        self.assertEqual(plan["counts"]["total_action_items"], 8)
        self.assertEqual(plan["counts"]["target_failing_items"], 4)
        ordered_prs = [entry["pr"] for entry in plan["spawn_new"]]
        # Ready before Draft; ci_failed -> lint_failed -> ci_stalled
        self.assertEqual(ordered_prs, [104, 103, 102, 101])

    def test_workspace_matching_priorities_and_multi_pr_guard(self) -> None:
        workspaces = [
            _make_ws("w_self", "CBRD-201-pr-201", is_self=True),
            _make_ws("w_del", "CBRD-201-pr-201", deleted_hint=True),
            _make_ws("w1", "CBRD-201-pr-201", cwd="/home/vimkim/gh/cb/CBRD-201"),
            _make_ws("w2", "work-pr-202-fix", cwd="/home/vimkim/gh/cb/other"),
            _make_ws("w3", "CBRD-203", cwd="/home/vimkim/gh/cb/CBRD-203-alt"),
            _make_ws("w4", "custom-label", cwd="/home/vimkim/gh/cb/CBRD-204"),
            _make_ws("w5", "CBRD-205", cwd="/home/vimkim/gh/cb/CBRD-205"),
        ]
        items = [
            _make_item(201, cbrd="CBRD-201", required_codes=["ci_failed"], run_id="1"),
            _make_item(202, cbrd="CBRD-202", required_codes=["ci_failed"], run_id="2"),
            _make_item(203, cbrd="CBRD-203", required_codes=["ci_failed"], run_id="3"),
            _make_item(204, cbrd="CBRD-204", required_codes=["ci_failed"], run_id="4"),
            # Two PRs share CBRD-205 -> must NOT fallback to w5
            _make_item(205, cbrd="CBRD-205", required_codes=["ci_failed"], run_id="5"),
            _make_item(206, cbrd="CBRD-205", required_codes=["ci_failed"], run_id="6"),
        ]
        plan = ps.plan_patrol_tick(
            _wrap_action(items),
            _wrap_spaces(workspaces),
            ps.empty_state(),
            now=1000.0,
            max_new=10,
            max_active=10,
        )
        matched = {e["pr"]: (e["workspace"]["workspace_id"], e["workspace"]["match_reason"]) for e in plan["dispatch_existing"]}
        self.assertEqual(matched[201], ("w1", "exact_label"))
        self.assertEqual(matched[202], ("w2", "pr_number_in_label"))
        self.assertEqual(matched[203], ("w3", "ticket_label"))
        self.assertEqual(matched[204], ("w4", "ticket_cwd"))
        spawned_prs = {e["pr"] for e in plan["spawn_new"]}
        self.assertEqual(spawned_prs, {205, 206})

    def test_workspace_matching_excludes_review_spaces(self) -> None:
        workspaces = [
            _make_ws("w_rev_8844", "CBRD-8844-pr-8844-review", cwd="/home/vimkim/gh/cb/CBRD-8844"),
            _make_ws("w_rev_8845", "PR-8845-review", cwd="/home/vimkim/gh/cb/PR-8845"),
            _make_ws("w_rev_8846", "CBRD-8846-pr-8846-review", cwd="/home/vimkim/gh/cb/CBRD-8846-pr-8846"),
            _make_ws("w_impl_8846", "CBRD-8846-pr-8846", cwd="/home/vimkim/gh/cb/CBRD-8846"),
            _make_ws("w_rev_8847", "CBRD-8847-pr-8847-review", cwd="/home/vimkim/gh/cb/CBRD-8847-pr-8847"),
            _make_ws("w_impl_8847", "CBRD-8847", cwd="/home/vimkim/gh/cb/CBRD-8847"),
            _make_ws("w_rev_8848", "work-pr-8848-review", cwd="/home/vimkim/gh/cb/other"),
        ]
        items = [
            _make_item(8844, cbrd="CBRD-8844", required_codes=["ci_failed"], run_id="1"),
            _make_item(8845, cbrd=None, required_codes=["ci_failed"], run_id="2"),
            _make_item(8846, cbrd="CBRD-8846", required_codes=["ci_failed"], run_id="3"),
            _make_item(8847, cbrd="CBRD-8847", required_codes=["ci_failed"], run_id="4"),
            _make_item(8848, cbrd="CBRD-8848", required_codes=["ci_failed"], run_id="5"),
        ]
        plan = ps.plan_patrol_tick(
            _wrap_action(items),
            _wrap_spaces(workspaces),
            ps.empty_state(),
            now=1000.0,
            max_new=10,
            max_active=10,
        )
        matched = {
            e["pr"]: (e["workspace"]["workspace_id"], e["workspace"]["match_reason"])
            for e in plan["dispatch_existing"]
        }
        self.assertEqual(matched, {8846: ("w_impl_8846", "exact_label"), 8847: ("w_impl_8847", "ticket_label")})
        spawned_prs = {e["pr"] for e in plan["spawn_new"]}
        self.assertEqual(spawned_prs, {8844, 8845, 8848})

    def test_busy_and_blocked_classifications(self) -> None:
        workspaces = [
            _make_ws("w1", "CBRD-301-pr-301", status="working"),
            _make_ws("w2", "CBRD-302-pr-302", status="idle", any_working=True),
            _make_ws("w3", "CBRD-303-pr-303", status="blocked"),
            _make_ws("w4", "CBRD-304-pr-304", status="done", any_blocked=True),
            _make_ws("w5", "CBRD-305-pr-305", status="busy_bg"),
        ]
        items = [
            _make_item(301, cbrd="CBRD-301", required_codes=["ci_failed"], run_id="1"),
            _make_item(302, cbrd="CBRD-302", required_codes=["ci_failed"], run_id="2"),
            _make_item(303, cbrd="CBRD-303", required_codes=["ci_failed"], run_id="3"),
            _make_item(304, cbrd="CBRD-304", required_codes=["ci_failed"], run_id="4"),
            _make_item(305, cbrd="CBRD-305", required_codes=["ci_failed"], run_id="5"),
        ]
        plan = ps.plan_patrol_tick(
            _wrap_action(items),
            _wrap_spaces(workspaces),
            ps.empty_state(),
            now=1000.0,
        )
        self.assertEqual({e["pr"] for e in plan["skip_busy"]}, {301, 302, 305})
        self.assertEqual({e["pr"] for e in plan["escalate_blocked"]}, {303, 304})

    def test_cooldown_new_run_reset_and_circuit_breaker(self) -> None:
        state = ps.empty_state()
        workspaces = [_make_ws("w1", "CBRD-401-pr-401", status="done")]
        item_r1 = _make_item(401, cbrd="CBRD-401", required_codes=["ci_failed"], run_id="9001")
        sig_r1 = ps.build_signature(item_r1)
        self.assertEqual(sig_r1, "ci_failed|run:9001")

        # Dispatch 1 at t=1000
        ps.record_dispatch_in_state(
            state,
            pr_key="engine:401",
            pr=401,
            repo="CUBRID/cubrid",
            cbrd="CBRD-401",
            codes=["ci_failed"],
            signature=sig_r1,
            head_sha="abc",
            run_id="9001",
            workspace_id="w1",
            workspace_label="CBRD-401-pr-401",
            cwd="/home/vimkim/gh/cb/CBRD-401",
            now=1000.0,
        )

        # Within cooldown (t=1500, cooldown=2700) -> skip_cooldown
        plan1 = ps.plan_patrol_tick(_wrap_action([item_r1]), _wrap_spaces(workspaces), state, now=1500.0)
        self.assertEqual(len(plan1["skip_cooldown"]), 1)
        self.assertEqual(plan1["skip_cooldown"][0]["cooldown_remaining_sec"], 2200)

        # New run_id at t=1500 -> new signature bypasses cooldown immediately
        item_r2 = _make_item(401, cbrd="CBRD-401", required_codes=["ci_failed"], run_id="9002")
        plan2 = ps.plan_patrol_tick(_wrap_action([item_r2]), _wrap_spaces(workspaces), state, now=1500.0)
        self.assertEqual(len(plan2["dispatch_existing"]), 1)

        # Hit same-signature max_attempts=3 -> circuit breaker
        sig_r2 = ps.build_signature(item_r2)
        for t in (1500.0, 4500.0, 7500.0):
            ps.record_dispatch_in_state(
                state,
                pr_key="engine:401",
                pr=401,
                repo="CUBRID/cubrid",
                cbrd="CBRD-401",
                codes=["ci_failed"],
                signature=sig_r2,
                head_sha="abc",
                run_id="9002",
                workspace_id="w1",
                workspace_label="CBRD-401-pr-401",
                cwd="/home/vimkim/gh/cb/CBRD-401",
                now=t,
            )
        plan3 = ps.plan_patrol_tick(
            _wrap_action([item_r2]), _wrap_spaces(workspaces), state, now=20000.0, max_attempts=3
        )
        self.assertEqual(len(plan3["escalate_circuit_breaker"]), 1)
        self.assertIn("same_signature_attempts>=3", plan3["escalate_circuit_breaker"][0]["breaker_reason"])

        # Different signature still blocked if total_dispatches >= max_attempts * 2 (2*2=4 here with max_attempts=2)
        plan4 = ps.plan_patrol_tick(
            _wrap_action([_make_item(401, cbrd="CBRD-401", required_codes=["ci_failed"], run_id="9003")]),
            _wrap_spaces(workspaces),
            state,
            now=20000.0,
            max_attempts=2,
        )
        self.assertEqual(len(plan4["escalate_circuit_breaker"]), 1)
        self.assertIn("total_dispatches>=4", plan4["escalate_circuit_breaker"][0]["breaker_reason"])

    def test_caps_and_resolved_detection(self) -> None:
        state = ps.empty_state()
        ps.record_dispatch_in_state(
            state,
            pr_key="engine:500",
            pr=500,
            repo="CUBRID/cubrid",
            cbrd="CBRD-500",
            codes=["ci_failed"],
            signature="ci_failed|run:50",
            head_sha="sha",
            run_id="50",
            workspace_id="w500",
            workspace_label="CBRD-500-pr-500",
            cwd="/home/vimkim/gh/cb/CBRD-500",
            now=500.0,
        )
        workspaces = [
            _make_ws("w500", "CBRD-500-pr-500", status="done"),
            _make_ws("w501", "CBRD-501-pr-501", status="working"),
        ]
        items = [
            _make_item(501, cbrd="CBRD-501", required_codes=["ci_failed"], run_id="1"),
            _make_item(502, cbrd="CBRD-502", required_codes=["ci_failed"], run_id="2"),
            _make_item(503, cbrd="CBRD-503", required_codes=["ci_failed"], run_id="3"),
            _make_item(504, cbrd="CBRD-504", required_codes=["ci_failed"], run_id="4"),
        ]
        plan = ps.plan_patrol_tick(
            _wrap_action(items),
            _wrap_spaces(workspaces),
            state,
            now=1000.0,
            max_new=2,
            max_active=4,
        )
        # engine:500 dropped from failing items -> resolved
        self.assertEqual([r["pr_key"] for r in plan["resolved"]], ["engine:500"])
        self.assertEqual([s["pr"] for s in plan["spawn_new"]], [502, 503])
        self.assertEqual([d["pr"] for d in plan["deferred_cap"]], [504])
        self.assertEqual(plan["deferred_cap"][0]["defer_reason"], "max_new_per_tick")

    def test_cli_end_to_end_persistence_and_rotate_note(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            state_file = tmp_dir / "state.json"
            action_file = tmp_dir / "action.json"
            spaces_file = tmp_dir / "spaces.json"

            action_file.write_text(
                json.dumps(
                    _wrap_action(
                        [_make_item(601, cbrd="CBRD-601", draft=True, required_codes=["lint_failed"])]
                    )
                ),
                encoding="utf-8",
            )
            spaces_file.write_text(json.dumps(_wrap_spaces([])), encoding="utf-8")

            scan_res = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    "scan",
                    "--state-file",
                    str(state_file),
                    "--action-json",
                    str(action_file),
                    "--spaces-json",
                    str(spaces_file),
                    "--now",
                    "1000",
                    "--json",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            scan_data = json.loads(scan_res.stdout)["data"]
            self.assertEqual(len(scan_data["spawn_new"]), 1)
            sig = scan_data["spawn_new"][0]["signature"]

            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    "record-dispatch",
                    "--state-file",
                    str(state_file),
                    "--pr-key",
                    "engine:601",
                    "--pr",
                    "601",
                    "--repo",
                    "CUBRID/cubrid",
                    "--cbrd",
                    "CBRD-601",
                    "--codes",
                    "lint_failed",
                    "--signature",
                    sig,
                    "--workspace-id",
                    "w601",
                    "--workspace-label",
                    "CBRD-601-pr-601",
                    "--cwd",
                    "/home/vimkim/gh/cb/CBRD-601-pr-601",
                    "--now",
                    "1000",
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            note_res = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "rotate-note", "--state-file", str(state_file)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertIn("ACTIVE_SKILL: /cubrid-pr-patrol", note_res.stdout)
            self.assertIn("engine:601", note_res.stdout)

            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    "mark-resolved",
                    "--state-file",
                    str(state_file),
                    "--pr-key",
                    "engine:601",
                    "--now",
                    "2000",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            loaded = ps.load_state(state_file)
            self.assertEqual(loaded["tracked"]["engine:601"]["status"], "resolved")

            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    "reset",
                    "--state-file",
                    str(state_file),
                    "--pr",
                    "601",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            loaded_after_reset = ps.load_state(state_file)
            self.assertEqual(loaded_after_reset["tracked"]["engine:601"]["attempts"], 0)
            self.assertEqual(loaded_after_reset["tracked"]["engine:601"]["total_dispatches"], 0)

    def test_force_merge_buckets_skip_ci_dispatch(self) -> None:
        items = [
            {
                **_make_item(701, cbrd="CBRD-701", required_codes=["force_merge_ready"]),
                "merge_state": "force_merge_ready",
            },
            {
                **_make_item(702, cbrd="CBRD-702", required_codes=["ci_failed"]),
                "merge_state": "force_merge_requested",
                "wait_texts": ["@mhoh3963 강제 머지 대기"],
            },
            {
                **_make_item(703, cbrd="CBRD-703", required_codes=["force_merge_held", "ci_failed"]),
            },
        ]
        plan = ps.plan_patrol_tick(
            _wrap_action(items),
            _wrap_spaces([]),
            ps.empty_state(),
            now=1000.0,
        )
        self.assertEqual([e["pr"] for e in plan["force_merge_ready"]], [701])
        self.assertEqual([e["pr"] for e in plan["force_merge_requested"]], [702])
        self.assertEqual([e["pr"] for e in plan["force_merge_held"]], [703])
        self.assertEqual(plan["spawn_new"], [])
        self.assertEqual(plan["dispatch_existing"], [])


if __name__ == "__main__":
    unittest.main()
